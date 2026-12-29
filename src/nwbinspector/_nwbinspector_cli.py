"""Primary functions for inspecting NWBFiles."""

import importlib
import importlib.metadata
import json
import os
from pathlib import Path
from typing import Union

import click

from ._configuration import load_config
from ._dandi_inspection import inspect_dandi_file_path, inspect_dandiset, inspect_url
from ._formatting import (
    InspectorOutputJSONEncoder,
    _get_report_header,
    format_messages,
    print_to_console,
    save_report,
)
from ._nwb_inspection import inspect_all
from ._types import Importance
from .tools import get_nwb_assets_from_dandiset
from .tools._read_nwbfile import _MissingHdmfZarrError
from .utils import get_nwbfiles_from_path, strtobool


@click.command()
@click.argument("path", nargs=1)
@click.option(
    "--stream",
    help="Whether or not to stream file content from the DANDI archive. Automatically enabled if path is a URL.",
    is_flag=True,
    required=False,
    default=False,
)
@click.option(
    "--version-id",
    help=(
        "The version ID of the Dandiset to inspect. Defaults to the most recent published version, or to the draft if "
        "the Dandiset has never been published. Use '--version-id draft' to inspect the draft of a published Dandiset."
    ),
    type=str,
    required=False,
    default=None,
)
@click.option(
    "--report-file-path",
    default=None,
    help="Save path for the report file.",
    type=click.Path(writable=True),
)
@click.option(
    "--config",
    help="Name of internal config or path to a custom YAML file.",
    type=str,
    required=False,
    default=None,
)
@click.option("--levels", help="Comma-separated names of InspectorMessage attributes to organize by.")
@click.option(
    "--reverse", help="Comma-separated booleans corresponding to reversing the order for each value of 'levels'."
)
@click.option("--overwrite", help="Overwrite an existing report file at the location.", is_flag=True)
@click.option("--ignore", help="Comma-separated names of checks to skip.")
@click.option("--select", help="Comma-separated names of checks to run.")
@click.option(
    "--threshold",
    default="BEST_PRACTICE_SUGGESTION",
    type=click.Choice(["CRITICAL", "BEST_PRACTICE_VIOLATION", "BEST_PRACTICE_SUGGESTION"]),
    help="Ignores tests with an assigned importance below this threshold.",
)
@click.option("--json-file-path", help="Write json output to this location.")
@click.option("--n-jobs", help="Number of jobs to use in parallel.", default=1)
@click.option("--skip-validate", help="Skip the PyNWB validation step.", is_flag=True)
@click.option(
    "--detailed",
    help=(
        "If file_path is the last of 'levels' (the default), identical checks will be aggregated in the display. "
        "Use '--detailed' to see the complete report."
    ),
    is_flag=True,
)
@click.option("--progress-bar", help="Set this flag to False to disable display of the progress bar.")
@click.option(
    "--modules",
    help="Modules to import prior to reading the file(s). Necessary for registration of custom checks functions.",
    type=str,
    required=False,
    default=None,
)
@click.version_option(version=importlib.metadata.version(distribution_name="nwbinspector"))
def _nwbinspector_cli(
    *,
    path: str,
    stream: bool = False,
    version_id: Union[str, None] = None,
    report_file_path: Union[str, None] = None,
    config: Union[str, None] = None,
    levels: Union[str, None] = None,
    reverse: Union[str, None] = None,
    overwrite: bool = False,
    ignore: Union[str, None] = None,
    select: Union[str, None] = None,
    threshold: str = "BEST_PRACTICE_SUGGESTION",
    json_file_path: Union[str, None] = None,
    n_jobs: int = 1,
    skip_validate: bool = False,
    detailed: bool = False,
    progress_bar: Union[str, None] = None,
    modules: Union[str, None] = None,
) -> None:
    """
    Run the NWB Inspector via the command line.

    Example Usage
    -------------
    nwbinspector path/to/folder

    nwbinspector path/to/file.nwb

    nwbinspector 000003 --stream

    nwbinspector 000003:sub-YutaMouse39/sub-YutaMouse39_ses-YutaMouse39-150727_behavior+ecephys.nwb  \
      --stream --version-id draft
    """
    path_is_url = path.startswith("https://")
    stream = True if path_is_url else stream

    if stream is True and config is not None and config != "dandi":
        message = (
            "File content originates from DANDI, but a custom config was specified. "
            "The 'dandi' config will be used instead."
        )
        raise ValueError(message)
    elif stream is True and config is None:
        config = "dandi"

    handled_config = config if config is None else load_config(filepath_or_keyword=config)
    handled_levels = ["importance", "file_path"] if levels is None else levels.split(",")
    handled_reverse = [False] * len(handled_levels) if reverse is None else [strtobool(x) for x in reverse.split(",")]
    handled_ignore = ignore if ignore is None else ignore.split(",")
    handled_select = select if select is None else select.split(",")
    handled_importance_threshold = Importance[threshold]
    show_progress_bar = True if progress_bar is None else strtobool(progress_bar)
    handled_modules = [] if modules is None else modules.split(",")

    # Refuse an existing output file before the inspection runs, so the user does not learn of it only after a
    # whole folder or dandiset has been scanned
    for output_file_path in (json_file_path, report_file_path):
        if output_file_path is not None and Path(output_file_path).exists() and not overwrite:
            raise FileExistsError(
                f"The file {output_file_path} already exists! Pass the '--overwrite' flag to overwrite."
            )

    # Trigger the import of custom checks that have been registered and exposed to their respective modules
    for module in handled_modules:
        importlib.import_module(name=module)

    # Scan entire Dandiset
    if stream and ":" not in path:
        dandiset_id = path
        dandiset_version = version_id

        messages_iterator = inspect_dandiset(
            dandiset_id=dandiset_id,
            dandiset_version=dandiset_version,
            config=handled_config,
            ignore=handled_ignore,
            select=handled_select,
            importance_threshold=handled_importance_threshold,
            skip_validate=skip_validate,
            show_progress_bar=show_progress_bar,
        )
        nwb_assets = get_nwb_assets_from_dandiset(dandiset_id=dandiset_id, dandiset_version=dandiset_version)
        nfiles_detected = len(nwb_assets)
    # Scan a single NWB file in a Dandiset
    elif stream and ":" in path and not path_is_url:
        dandiset_id, dandi_file_path = path.split(":")
        dandiset_version = version_id

        messages_iterator = inspect_dandi_file_path(
            dandi_file_path=dandi_file_path,
            dandiset_id=dandiset_id,
            dandiset_version=dandiset_version,
            config=handled_config,
            ignore=handled_ignore,
            select=handled_select,
            importance_threshold=handled_importance_threshold,
            skip_validate=skip_validate,
        )
        nfiles_detected = 1
    # Scan single NWB file at URL
    elif stream and path_is_url:
        dandi_s3_url = path

        messages_iterator = inspect_url(
            url=dandi_s3_url,
            config=handled_config,
            ignore=handled_ignore,
            select=handled_select,
            importance_threshold=handled_importance_threshold,
            skip_validate=skip_validate,
        )
        nfiles_detected = 1
    # Scan local file/folder
    else:  # stream is False
        messages_iterator = inspect_all(
            path=path,
            config=handled_config,
            ignore=handled_ignore,
            select=handled_select,
            importance_threshold=handled_importance_threshold,
            n_jobs=n_jobs,
            skip_validate=skip_validate,
            progress_bar=show_progress_bar,
            modules=handled_modules,
        )
        nfiles_detected = len(get_nwbfiles_from_path(path=path))
    try:
        messages = list(messages_iterator)
    except _MissingHdmfZarrError as exception:
        # Surface the missing-hdmf-zarr install hint as a clean one-liner instead of a traceback.
        click.echo(f"Error: {exception}", err=True)
        raise SystemExit(1)

    if json_file_path is not None:
        with open(file=json_file_path, mode="w") as fp:
            json_report = dict(header=_get_report_header(), messages=messages)
            json.dump(obj=json_report, fp=fp, cls=InspectorOutputJSONEncoder)
            print(f"{os.linesep*2}Report saved to {str(Path(json_file_path).absolute())}!{os.linesep}")

    formatted_messages = format_messages(
        messages=messages,
        levels=handled_levels,
        reverse=handled_reverse,
        detailed=detailed,
        nfiles_detected=nfiles_detected,
    )
    print_to_console(formatted_messages=formatted_messages)
    if report_file_path is not None:
        save_report(report_file_path=report_file_path, formatted_messages=formatted_messages, overwrite=overwrite)
        print(f"{os.linesep*2}Report saved to {str(Path(report_file_path).absolute())}!{os.linesep}")
