"""Primary functions for inspecting NWBFiles."""

import json
from collections.abc import Callable, Iterable
from difflib import get_close_matches
from pathlib import Path
from types import FunctionType
from typing import Optional, Union

import jsonschema
import yaml

from ._registration import Importance, available_checks

INTERNAL_CONFIGS: dict[str, Path] = dict(
    dandi=Path(__file__).parent / "_internal_configs" / "dandi.inspector_config.yaml",
)


def validate_config(config: dict) -> None:
    """Validate an instance of configuration against the official schema."""
    config_schema_file_path = Path(__file__).parent / "_internal_configs" / "config.schema.json"
    with open(file=config_schema_file_path, mode="r") as fp:
        schema = json.load(fp=fp)
    jsonschema.validate(instance=config, schema=schema)


def _copy_function(function: Callable) -> Callable:
    """Copy the core parts of a given function, excluding wrappers, then return a new function."""
    copied_function = FunctionType(
        function.__code__, function.__globals__, function.__name__, function.__defaults__, function.__closure__
    )

    # in case f was given attrs (note this dict is a shallow copy)
    copied_function.__dict__.update(function.__dict__)

    return copied_function


def copy_check(check: Callable) -> Callable:
    """
    Copy a check function so that internal attributes can be adjusted without changing the original function.

    Required to ensure our configuration of functions in the registry does not effect the registry itself.

    Also copies the wrapper for auto-parsing results,
    see https://github.com/NeurodataWithoutBorders/nwbinspector/pull/218 for explanation.
    """
    copied_check = _copy_function(function=check)
    copied_check.__wrapped__ = _copy_function(function=check.__wrapped__)  # type: ignore

    return copied_check


def load_config(filepath_or_keyword: Union[str, Path]) -> dict:
    """
    Load a config dictionary either via keyword search of the internal configs, or an explicit filepath.

    Currently supported keywords are:
        - 'dandi'
            For all DANDI archive related practices, including validation and upload.
    """
    file = INTERNAL_CONFIGS.get(str(filepath_or_keyword), filepath_or_keyword)
    with open(file=file, mode="r") as stream:
        config = yaml.safe_load(stream=stream)

    return config


def _validate_check_names(names: Iterable[str], checks: list, source: str) -> None:
    """Raise a ValueError if any of the names does not belong to a registered check or to one of the given checks."""
    known_names = {check.__name__ for check in [*available_checks, *checks]}
    unknown_names = [name for name in names if name not in known_names]
    if not unknown_names:
        return None

    descriptions = []
    for name in unknown_names:
        # The shared 'check_' prefix makes unrelated names look similar, so require more than the default cutoff of 0.6
        close_matches = get_close_matches(word=name, possibilities=sorted(known_names), n=1, cutoff=0.8)
        descriptions.append(f"'{name}'" + (f" (did you mean '{close_matches[0]}'?)" if close_matches else ""))
    raise ValueError(
        f"Unknown check name(s) in {source}: {', '.join(descriptions)}. If a check comes from another module, import "
        "that module first (the '--modules' flag on the command line)."
    )


def configure_checks(
    checks: Optional[list] = None,
    config: Optional[dict] = None,
    ignore: Optional[list[str]] = None,
    select: Optional[list[str]] = None,
    importance_threshold: Importance = Importance.BEST_PRACTICE_SUGGESTION,
) -> list:
    """
    Filter a list of check functions (the entire base registry by default) according to the configuration.

    Parameters
    ----------
    checks : list of check functions, optional
        If None, defaults to all registered checks.
    config : dict
        Dictionary valid against our JSON configuration schema.
        Can specify a mapping of importance levels and list of check functions whose importance you wish to change.
        Typically loaded via json.load from a valid .json file
    ignore: list, optional
        Names of functions to skip.
    select: list, optional
        If loading all registered checks, this can be shorthand for selecting only a handful of them.
        An empty list selects no checks.
    importance_threshold : string, optional
        Ignores all tests with an post-configuration assigned importance below this threshold.
        Importance has three levels:

            CRITICAL
                - potentially incorrect data
            BEST_PRACTICE_VIOLATION
                - very suboptimal data representation
            BEST_PRACTICE_SUGGESTION
                - improvable data representation

        The default is the lowest level, BEST_PRACTICE_SUGGESTION.

    Raises
    ------
    ValueError
        If 'ignore', 'select', or the config names a check that does not exist.
    """
    checks = available_checks if checks is None else checks

    if ignore is not None and select is not None:
        raise ValueError("Options 'ignore' and 'select' cannot both be used.")
    _validate_check_names(names=ignore or [], checks=checks, source="'ignore'")
    _validate_check_names(names=select or [], checks=checks, source="'select'")
    if config is not None:
        validate_config(config=config)
        config_names = [name for names in config.values() for name in names]
        _validate_check_names(names=config_names, checks=checks, source="the config")

    return _apply_configuration(
        checks=checks, config=config, ignore=ignore, select=select, importance_threshold=importance_threshold
    )


def _apply_configuration(
    checks: list,
    config: Optional[dict],
    ignore: Optional[list[str]],
    select: Optional[list[str]],
    importance_threshold: Importance,
) -> list:
    """
    Filter the checks as described in `configure_checks`, without requiring every name to exist.

    The workers of a parallel `inspect_all` call this directly. The names were already validated in the parent process,
    and a check registered in a script or notebook may be missing from the registry of a worker.
    """
    if importance_threshold not in Importance:
        raise ValueError(
            f"Indicated importance_threshold ({importance_threshold}) is not a valid importance level! Please choose "
            "from [CRITICAL_IMPORTANCE, BEST_PRACTICE_VIOLATION, BEST_PRACTICE_SUGGESTION]."
        )

    checks_out: list = []
    if config is not None:
        ignore = list(ignore) if ignore is not None else []  # copy, so SKIP entries never leak into the caller's list
        for check in checks:
            mapped_check = copy_check(check=check)
            for importance_name, func_names in config.items():
                if check.__name__ in func_names:
                    if importance_name == "SKIP":
                        ignore.append(check.__name__)
                        continue
                    mapped_check.importance = Importance[importance_name]  # type: ignore
                    # Output wrappers are apparently parsed at time of wrapping not of time of output return...
                    # Attempting to re-wrap the copied function if the importance level is being adjusted...
                    # From https://github.com/NeurodataWithoutBorders/nwbinspector/issues/302
                    # new_check_wrapper = _copy_function(function=mapped_check.__wrapped__)
                    # new_check_wrapper.importance = Importance[importance_name]
                    # mapped_check.__wrapped__ = new_check_wrapper
            checks_out.append(mapped_check)
    else:
        checks_out = checks
    if select is not None:
        checks_out = [x for x in checks_out if x.__name__ in select]
    elif ignore:
        checks_out = [x for x in checks_out if x.__name__ not in ignore]
    if importance_threshold:
        checks_out = [x for x in checks_out if x.importance.value >= importance_threshold.value]  # type: ignore

    return checks_out
