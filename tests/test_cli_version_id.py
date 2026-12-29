"""Tests of the `--version-id` option of the CLI that do not require a network connection."""

from unittest.mock import patch

import pytest
from click.testing import CliRunner

from nwbinspector._nwbinspector_cli import _nwbinspector_cli


@pytest.mark.parametrize("extra_arguments, expected_version", [([], None), (["--version-id", "draft"], "draft")])
def test_version_id_is_forwarded(extra_arguments, expected_version):
    """Without the option, the version is None, which the DANDI client resolves to the latest published version."""
    with (
        patch("nwbinspector._nwbinspector_cli.inspect_dandiset", return_value=[]) as mock_inspect_dandiset,
        patch("nwbinspector._nwbinspector_cli.get_nwb_assets_from_dandiset", return_value=[]) as mock_get_assets,
    ):
        result = CliRunner().invoke(_nwbinspector_cli, ["000003", "--stream", *extra_arguments])

    assert result.exit_code == 0
    assert mock_inspect_dandiset.call_args.kwargs["dandiset_version"] == expected_version
    assert mock_get_assets.call_args.kwargs["dandiset_version"] == expected_version


def test_version_id_help_describes_the_default():
    """The help used to say that the default is the draft."""
    result = CliRunner().invoke(_nwbinspector_cli, ["--help"])

    assert "Defaults to the most recent published version" in " ".join(result.output.split())
