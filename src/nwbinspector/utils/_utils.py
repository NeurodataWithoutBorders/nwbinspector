"""Commonly reused logic for evaluating conditions; must not have external dependencies."""

import json
import os
import re
from functools import lru_cache
from importlib import import_module
from importlib.metadata import version as importlib_version
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional, TypeVar, Union

import h5py
import numpy as np
from hdmf.backends.hdf5.h5_utils import H5Dataset
from numpy.typing import ArrayLike
from packaging import version

if TYPE_CHECKING:
    import zarr

# TODO: deprecat these in favor of explicit typing
PathType = TypeVar("PathType", str, Path)  # For types that can be either files or folders
FilePathType = TypeVar("FilePathType", str, Path)
OptionalListOfStrings = Optional[list[str]]

dict_regex = r"({.+:.+})"  # TODO: remove this from global scope
MAX_CACHE_ITEMS = 1000  # lru_cache default is 128 calls of matching input/output, but might need more to get use here


@lru_cache(maxsize=MAX_CACHE_ITEMS)
def _cache_data_retrieval_command(
    data: 'Union[h5py.Dataset, "zarr.Array"]',
    reduced_selection: tuple[tuple[Optional[int], Optional[int], Optional[int]]],
) -> np.ndarray:
    """LRU caching for _cache_data_selection cannot be applied to list inputs; this expects the tuple or Dataset."""
    selection = tuple([slice(*reduced_slice) for reduced_slice in reduced_selection])  # reconstitute the slices
    return data[selection]


def cache_data_selection(data: Union[h5py.Dataset, ArrayLike], selection: Union[slice, tuple[slice]]) -> np.ndarray:
    """Extract the selection lazily from the data object for efficient caching (most beneficial during streaming)."""
    if isinstance(data, np.memmap):  # np.memmap objects are not hashable - simply return the selection lazily
        return data[selection]
    if not (
        isinstance(data, h5py.Dataset) or isinstance(data, H5Dataset)
    ):  # No need to attempt to cache if data is already in-memory
        # Cast as numpy array for efficient fancy indexing
        # Note that this technically copies the entire data, so could use more than 2x RAM for that object
        return np.array(data)[selection]

    # Slices aren't hashable, but their reduced representation is
    if isinstance(selection, slice):  # A single slice
        reduced_selection = tuple([selection.__reduce__()[1]])
    else:  # Iterable of slices
        reduced_selection = tuple([selection_slice.__reduce__()[1] for selection_slice in selection])
    return _cache_data_retrieval_command(data=data, reduced_selection=reduced_selection)


# These filters of HDF5 rearrange or verify the bytes of a chunk without making it smaller
_NON_COMPRESSION_FILTERS = (h5py.h5z.FILTER_SHUFFLE, h5py.h5z.FILTER_FLETCHER32)


def _is_hdf5_dataset_compressed(dataset: h5py.Dataset) -> bool:
    """
    Determine if an HDF5 dataset has a compression filter, including the filters that are provided by plugins.

    ``h5py.Dataset.compression`` is not used, because before h5py 3.16 it is None for every plugin filter, such as Zstd
    and Blosc. The filters are read from the metadata of the dataset, so the plugin does not have to be installed.
    """
    creation_properties = dataset.id.get_create_plist()
    filter_ids = [creation_properties.get_filter(index)[0] for index in range(creation_properties.get_nfilters())]

    return any(filter_id not in _NON_COMPRESSION_FILTERS for filter_id in filter_ids)


def format_byte_size(byte_size: int, units: str = "SI") -> str:
    """
    Format a number representing a total number of bytes into a convenient unit.

    Parameters
    ----------
    byte_size : int
        Total number of bytes to format.
    units : str, optional
        Convention for orders of magnitude to apply.
        May be either SI (orders of 1000) or binary (in memory, orders of 1024).
        The default is SI.
    """
    num = float(byte_size)
    prefixes = ["", "K", "M", "G", "T", "P", "E", "Z"]
    if units == "SI":
        order = 1000.0
        suffix = "B"
    elif units == "binary":
        order = 1024.0
        suffix = "iB"
    else:
        raise ValueError("'units' argument must be either 'SI' (for orders of 1000) or 'binary' (for orders of 1024).")
    for prefix in prefixes:
        if abs(num) < order:
            return f"{num:3.2f}{prefix}{suffix}"
        num /= order

    return f"{num:.2f}Y{suffix}"


def is_regular_series(series: np.ndarray, tolerance_decimals: int = 9) -> bool:
    """General purpose function for checking if the difference between all consecutive points in a series are equal."""
    uniq_diff_ts = np.unique(np.diff(series).round(decimals=tolerance_decimals))

    return len(uniq_diff_ts) == 1


def is_ascending_series(series: Union[h5py.Dataset, ArrayLike], nelems: Optional[int] = None) -> bool:
    """General purpose function for determining if a series is monotonic increasing."""
    if isinstance(series, h5py.Dataset):
        data = cache_data_selection(data=series, selection=slice(nelems))
    else:
        data = series[:nelems]

    # Remove NaN values from the series
    data = np.array(data)
    valid_data = data[~np.isnan(data)]

    # Compute the differences between consecutive elements
    differences = np.diff(valid_data)

    return np.all(differences >= 0)


def is_dict_in_string(string: str) -> bool:
    """
    Determine if the string value contains an encoded Python dictionary.

    Can also be the direct results of string casting a dictionary, *e.g.*, ``str(dict(a=1))``.
    """
    return any(re.findall(pattern=dict_regex, string=string))


def is_string_json_loadable(string: str) -> bool:
    """
    Determine if the serialized dictionary is a JSON object.

    Rather than constructing a complicated regex pattern, a simple try/except of the json.load should suffice.
    """
    try:
        json.loads(string)
        return True
    except json.JSONDecodeError:
        return False


def is_module_installed(module_name: str) -> bool:
    """
    Check if the given module is installed on the system.

    Used for lazy imports.
    """
    try:
        import_module(name=module_name)
        return True
    except ModuleNotFoundError:
        return False


def get_package_version(name: str) -> version.Version:
    """
    Retrieve the version of a package regardless of if it has a __version__ attribute set.

    Parameters
    ----------
    name : str
        Name of package.

    Returns
    -------
    version : Version
        The package version as an object from packaging.version.Version, which allows comparison to other versions.

    Raises
    ------
    importlib.metadata.PackageNotFoundError
        If no distribution with that name is installed.
    """
    return version.parse(importlib_version(name))


def calculate_number_of_cpu(requested_cpu: int = 1) -> int:
    """
    Calculate the number CPUs to use with respect to negative slicing and check against maximal available resources.

    Parameters
    ----------
    requested_cpu : int, optional
        The desired number of CPUs to use.

        The default is 1.

    Raises
    ------
    ValueError
        If the request exceeds the number of available CPUs or is more negative than -(total_cpu - 1).
    """
    total_cpu = os.cpu_count() or 1  # Annotations say os.cpu_count can return None for some reason
    if requested_cpu > total_cpu:
        raise ValueError(f"Requested more CPUs ({requested_cpu}) than are available ({total_cpu})!")
    if requested_cpu < -(total_cpu - 1):
        raise ValueError(
            f"Requested CPUs ({requested_cpu}) is below the minimum of -{total_cpu - 1} "
            f"(negative values leave that many of the {total_cpu} available CPUs unused)!"
        )
    if requested_cpu > 0:
        return requested_cpu
    else:
        return total_cpu + requested_cpu


def get_data_shape(data: Any, strict_no_data_load: bool = False) -> Optional[tuple[int, ...]]:
    """
    Helper function used to determine the shape of the given array.

    Modified from hdmf.utils.get_data_shape to return shape instead of maxshape.

    In order to determine the shape of nested tuples, lists, and sets, this function
    recursively inspects elements along the dimensions, assuming that the data has a regular,
    rectangular shape. In the case of out-of-core iterators, this means that the first item
    along each dimension would potentially be loaded into memory. Set strict_no_data_load=True
    to enforce that this does not happen, at the cost that we may not be able to determine
    the shape of the array.

    Parameters
    ----------
    data : list, numpy.ndarray, DataChunkIterator, any object that support __len__ or .shape.
        Array for which we should determine the shape.
    strict_no_data_load : bool
        If True and data is an out-of-core iterator, None may be returned.
        If False (default), the first element of data may be loaded into memory.

    Returns
    -------
    data_shape : tuple[int], optional
        Tuple of ints indicating the size of known dimensions.
        Dimensions for which the size is unknown will be set to None.
    """

    def __get_shape_helper(local_data: Any) -> tuple[int, ...]:
        shape = list()
        if hasattr(local_data, "__len__"):
            shape.append(len(local_data))
            if len(local_data):
                el = next(iter(local_data))
                if not isinstance(el, (str, bytes)):
                    shape.extend(__get_shape_helper(el))
        return tuple(shape)

    if hasattr(data, "shape") and data.shape is not None:
        return data.shape
    if isinstance(data, dict):
        return None
    if hasattr(data, "__len__") and not isinstance(data, (str, bytes)):
        if not strict_no_data_load or isinstance(data, (list, tuple, set)):
            return __get_shape_helper(data)

    return None


def strtobool(val: str) -> bool:
    """
    Convert a string representation of truth to True or False.

    True values are 'y', 'yes', 't', 'true', 'on', and '1';
    False values are 'n', 'no', 'f', 'false', 'off', and '0'.
    Raises ValueError if 'val' is anything else.
    """
    if not isinstance(val, str):
        raise TypeError(f"Invalid type of {val!r} - must be str for `strtobool`")
    val = val.lower()
    if val in ("y", "yes", "t", "true", "on", "1"):
        return True
    elif val in ("n", "no", "f", "false", "off", "0"):
        return False
    else:
        raise ValueError(f"Invalid truth value {val!r}")


def get_nwbfiles_from_path(path: PathType) -> list[Path]:
    """
    Given a path, return a list of NWB files.

    A directory whose name ends with ``.nwb.zarr`` is treated as a single NWB file (a Zarr store),
    not as a folder to recurse into. Other directories are recursed for ``*.nwb*`` paths.
    """
    in_path = Path(path)
    if in_path.is_dir() and in_path.name.endswith(".nwb.zarr"):
        nwbfiles = [in_path]
    elif in_path.is_dir():
        nwbfiles = list(in_path.rglob("*.nwb*"))

        # Remove any macOS sidecar files
        nwbfiles = [nwbfile for nwbfile in nwbfiles if not nwbfile.name.startswith("._")]
    elif in_path.is_file():
        nwbfiles = [in_path]
    else:
        raise ValueError(f"{in_path} should be a directory or an NWB file.")

    return nwbfiles
