"""Tests of the Dandiset inspection that do not require a network connection."""

from unittest.mock import patch

import pytest
from pynwb import NWBHDF5IO

from nwbinspector import Importance, inspect_dandiset
from nwbinspector.testing import make_minimal_nwbfile

pytest.importorskip("remfile")


class MockAsset:
    """The parts of a DANDI asset that are used by the inspection, backed by a local file."""

    def __init__(self, path, local_path):
        self.path = path
        self.local_path = local_path

    def get_content_url(self, **kwargs):
        return str(self.local_path)


@pytest.fixture
def mock_dandiset(tmp_path):
    good_path = tmp_path / "good.nwb"
    with NWBHDF5IO(path=good_path, mode="w") as io:
        io.write(make_minimal_nwbfile())
    bad_path = tmp_path / "bad.nwb"
    bad_path.write_text("This is not an HDF5 file.")

    assets = [
        MockAsset(path="sub-1/bad.nwb", local_path=bad_path),
        MockAsset(path="sub-2/store.nwb.zarr", local_path=tmp_path / "store.nwb.zarr"),
        MockAsset(path="sub-3/good.nwb", local_path=good_path),
    ]
    with (
        patch("nwbinspector._dandi_inspection.get_nwb_assets_from_dandiset", return_value=assets),
        patch("remfile.File", side_effect=lambda url: open(file=url, mode="rb")),
    ):
        yield


def test_inspect_dandiset_continues_after_an_asset_that_cannot_be_read(mock_dandiset):
    """An unreadable asset used to raise, which lost the results of every asset after it."""
    messages = list(inspect_dandiset(dandiset_id="000000", select=["check_subject_exists"], show_progress_bar=False))

    assert [(message.file_path, message.importance) for message in messages] == [
        ("sub-1/bad.nwb", Importance.ERROR),
        ("sub-2/store.nwb.zarr", Importance.ERROR),
        ("sub-3/good.nwb", Importance.CRITICAL),
    ]
    assert "OSError" in messages[0].check_function_name
    assert "only supported for HDF5" in messages[1].message
    assert messages[2].check_function_name == "check_subject_exists"


def test_inspect_dandiset_raises_on_invalid_arguments(mock_dandiset):
    """A mistake in the arguments is not a problem with the assets, so it is raised instead of reported."""
    with pytest.raises(ValueError, match="cannot both be used"):
        list(
            inspect_dandiset(
                dandiset_id="000000",
                select=["check_subject_exists"],
                ignore=["check_subject_exists"],
                show_progress_bar=False,
            )
        )
