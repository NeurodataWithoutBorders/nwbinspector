"""Check functions that examine general NWBFile metadata."""

import re
from datetime import datetime
from difflib import get_close_matches
from pathlib import Path
from typing import Iterable, Optional

from isodate import Duration, parse_duration
from pynwb import NWBHDF5IO, NWBFile, ProcessingModule
from pynwb.file import Subject

from .._registration import Importance, InspectorMessage, register_check
from ..tools import get_nwbfile_path_from_internal_object
from ..utils import is_module_installed

_HAS_HDMF_ZARR = is_module_installed("hdmf_zarr")
if _HAS_HDMF_ZARR:
    from hdmf_zarr import NWBZarrIO

duration_regex = (
    r"^P(?!$)(\d+(?:\.\d+)?Y)?(\d+(?:\.\d+)?M)?(\d+(?:\.\d+)?W)?(\d+(?:\.\d+)?D)?(T(?=\d)(\d+(?:\.\d+)?H)?(\d+(?:\.\d+)"
    r"?M)?(\d+(?:\.\d+)?S)?)?$"
)
species_form_regex = r"([A-Z][a-z]* [a-z]+)|(http://purl.obolibrary.org/obo/NCBITaxon_\d+)"
weight_form_regex = r"(?i)^\d+(\.\d+)? (kg|g|mg|ug|μg|ng|pg)$"

# The species listed by at least 9 dandisets on the DANDI Archive (December 2026). "Bos taurus" is left out because
# the real species "Bos gaurus" would be reported as a misspelling of it.
COMMON_SPECIES = [
    "Caenorhabditis elegans",
    "Cricetulus griseus",
    "Danio rerio",
    "Drosophila melanogaster",
    "Homo sapiens",
    "Macaca fascicularis",
    "Macaca mulatta",
    "Macaca nemestrina",
    "Mus musculus",
    "Rattus norvegicus",
]

PROCESSING_MODULE_CONFIG = ["ophys", "ecephys", "icephys", "behavior", "misc", "ogen", "retinotopy"]


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=NWBFile)
def check_session_start_time_old_date(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """
    Check if the session_start_time was set to an appropriate value.

    Best Practice: :ref:`best_practice_global_time_reference`
    """
    session_start_time = nwbfile.session_start_time
    dummy_time = datetime(1980, 1, 1)

    tzinfo = session_start_time.tzinfo
    if tzinfo is not None:
        dummy_time = dummy_time.astimezone(tzinfo)

    if session_start_time <= dummy_time:
        return InspectorMessage(
            message=(f"The session_start_time ({session_start_time}) may not be set to the true date of the recording.")
        )

    return None


@register_check(importance=Importance.CRITICAL, neurodata_type=NWBFile)
def check_session_start_time_future_date(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """
    Check if the session_start_time was set to an appropriate value.

    Best Practice: :ref:`best_practice_global_time_reference`
    """
    session_start_time = nwbfile.session_start_time
    current_time = datetime.now()
    tzinfo = session_start_time.tzinfo
    if session_start_time.tzinfo is not None:
        current_time = current_time.astimezone(tzinfo)

    if session_start_time >= current_time:
        return InspectorMessage(
            message=f"The session_start_time ({session_start_time}) is set to a future date and time."
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=NWBFile)
def check_experimenter_exists(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """
    Check if an experimenter has been added for the session.

    Best Practice: :ref:`best_practice_experimenter`
    """
    if not nwbfile.experimenter:
        return InspectorMessage(message="Experimenter is missing.")

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=NWBFile)
def check_experimenter_form(nwbfile: NWBFile) -> Optional[Iterable[InspectorMessage]]:
    """
    Check the text form of each experimenter to see if it matches the DANDI regex pattern.

    Best Practice: :ref:`best_practice_experimenter`
    """
    if nwbfile.experimenter is None:
        return None
    if is_module_installed(module_name="dandi"):
        from dandischema.models import (
            NAME_PATTERN,  # for most up to date version of the regex
        )
    else:
        NAME_PATTERN = r"^([\w\s\-\.']+),\s+([\w\s\-\.']+)$"  # copied on 7/12/22

    for experimenter in nwbfile.experimenter:
        experimenter = experimenter.decode() if isinstance(experimenter, bytes) else experimenter
        if re.match(string=experimenter, pattern=NAME_PATTERN) is None:
            yield InspectorMessage(
                message=(
                    f"The name of experimenter '{experimenter}' does not match any of the accepted DANDI forms: "
                    "'LastName, Firstname', 'LastName, FirstName MiddleInitial.' or 'LastName, FirstName, MiddleName'."
                )
            )

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=NWBFile)
def check_experiment_description(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """Check if a description has been added for the session."""
    if not nwbfile.experiment_description:
        return InspectorMessage(message="Experiment description is missing.")

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=NWBFile)
def check_institution(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """Check if a description has been added for the session."""
    if not nwbfile.institution:
        return InspectorMessage(message="Metadata /general/institution is missing.")

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=NWBFile)
def check_keywords(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """Check if keywords have been added for the session."""
    if not nwbfile.keywords:
        return InspectorMessage(message="Metadata /general/keywords is missing.")

    return None


@register_check(importance=Importance.CRITICAL, neurodata_type=NWBFile)
def check_subject_exists(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """Check if subject exists."""
    if nwbfile.subject is None:
        return InspectorMessage(message="Subject is missing.")

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=NWBFile)
def check_doi_publications(nwbfile: NWBFile) -> Optional[Iterable[InspectorMessage]]:
    """Check if related_publications has been properly added as 'doi: ###' or an external 'doi' link."""
    valid_starts = ["doi:", "http://dx.doi.org/", "https://doi.org/"]

    if not nwbfile.related_publications:
        return None
    for publication in nwbfile.related_publications:
        publication = publication.decode() if isinstance(publication, bytes) else publication
        if not any((publication.startswith(valid_start) for valid_start in valid_starts)):
            yield InspectorMessage(
                message=(
                    f"Metadata /general/related_publications '{publication}' does not start with 'doi: ###' and is "
                    "not an external 'doi' link."
                )
            )

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=NWBFile)
def check_publication_list_format(nwbfile: NWBFile) -> Optional[Iterable[InspectorMessage]]:
    """
    Check if related_publications entries contain comma-separated values that should be separate list entries.

    Best Practice: :ref:`best_practice_doi_publications`
    """
    if not nwbfile.related_publications:
        return None
    for publication in nwbfile.related_publications:
        publication = publication.decode() if isinstance(publication, bytes) else publication
        # Check for comma-separated DOIs or URLs within a single entry
        # Look for patterns like "doi:xxx,doi:yyy" or "https://doi.org/xxx,https://doi.org/yyy"
        if "," in publication:
            # Check if the comma appears to separate multiple DOIs/URLs
            parts = [p.strip() for p in publication.split(",")]
            doi_indicators = ["doi:", "doi.org/"]
            doi_like_parts = [part for part in parts if any(indicator in part.lower() for indicator in doi_indicators)]
            if len(doi_like_parts) > 1:
                yield InspectorMessage(
                    message=(
                        f"Metadata /general/related_publications contains a comma-separated list '{publication}'. "
                        "Each publication should be a separate entry in the list, not combined in a single string."
                    )
                )

    return None


@register_check(importance=Importance.CRITICAL, neurodata_type=Subject)
def check_subject_age(subject: Subject) -> Optional[InspectorMessage]:
    """Check if the Subject age is in ISO 8601 or our extension of it for ranges."""
    if subject.age is None and subject.date_of_birth is None:
        return InspectorMessage(
            message="Subject is missing age and date_of_birth. Please specify at least one of these fields."
        )
    elif subject.age is None and subject.date_of_birth is not None:
        return None
    if re.fullmatch(pattern=duration_regex, string=subject.age):
        return None

    if subject.age.count("/") == 1:  # a range; more than one slash is malformed and falls through to the message
        subject_lower_age_bound, subject_upper_age_bound = subject.age.split("/")

        lower_valid = (
            re.fullmatch(pattern=duration_regex, string=subject_lower_age_bound) or subject_lower_age_bound == ""
        )
        upper_valid = (
            re.fullmatch(pattern=duration_regex, string=subject_upper_age_bound) or subject_upper_age_bound == ""
        )
        if lower_valid and upper_valid:
            return None

    return InspectorMessage(
        message=(
            f"Subject age, '{subject.age}', does not follow ISO 8601 duration format, e.g. 'P2Y' for 2 years "
            "or 'P23W' for 23 weeks. You may also specify a range using a '/' separator, e.g., 'P1D/P3D' for an "
            "age range somewhere from 1 to 3 days. If you cannot specify the upper bound of the range, "
            "you may leave the right side blank, e.g., 'P90Y/' means 90 years old or older."
        )
    )


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=Subject)
def check_subject_proper_age_range(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if the Subject age, if specified as duration range (e.g., 'P1D/P3D'), has properly increasing bounds.

    Best Practice: :ref:`best_practice_subject_age`
    """
    # More than one slash is malformed and is reported by check_subject_age, so only a single slash is a range here
    if subject.age is not None and subject.age.count("/") == 1:
        subject_lower_age_bound, subject_upper_age_bound = subject.age.split("/")

        if re.fullmatch(pattern=duration_regex, string=subject_lower_age_bound) and re.fullmatch(
            pattern=duration_regex, string=subject_upper_age_bound
        ):
            lower = parse_duration(subject_lower_age_bound)
            if isinstance(lower, Duration):
                lower = lower.totimedelta(end=datetime.now())

            upper = parse_duration(subject_upper_age_bound)
            if isinstance(upper, Duration):
                upper = upper.totimedelta(end=datetime.now())

            if lower >= upper:
                return InspectorMessage(
                    message=(
                        f"The durations of the Subject age range, '{subject.age}', are not strictly increasing. "
                        "The upper (right) bound should be a longer duration than the lower (left) bound."
                    )
                )

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=Subject)
def check_subject_age_reference(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if the Subject age reference, when specified, is one of the supported options.

    Best Practice: :ref:`best_practice_subject_age`
    """
    valid_options = ["birth", "gestational"]
    if subject.age__reference is not None and subject.age__reference not in valid_options:
        return InspectorMessage(
            message=(
                f"Subject age reference, '{subject.age__reference}', is not one of the valid options "
                f"({valid_options})."
            )
        )

    return None


@register_check(importance=Importance.CRITICAL, neurodata_type=Subject)
def check_subject_id_exists(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if subject_id is defined.

    Best Practice: :ref:`best_practice_subject_id`
    """
    if subject.subject_id is None:
        return InspectorMessage(message="subject_id is missing.")

    return None


@register_check(importance=Importance.CRITICAL, neurodata_type=Subject)
def check_subject_weight(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if subject weight follows the form '[numeric] [unit]', e.g. '2.3 kg'.

    The weight should include a numeric value followed by a space and a unit string.
    Without a unit, the weight is ambiguous.

    Best Practice: :ref:`best_practice_subject_weight`
    """
    if subject.weight is None:
        return None

    if not re.fullmatch(weight_form_regex, subject.weight):
        return InspectorMessage(
            message=(
                f"Subject weight '{subject.weight}' does not follow the expected form '[numeric] [unit]'. "
                "For example, '2.3 kg'. Without a unit, the weight is ambiguous. "
                "Valid units are: 'kg', 'g', 'mg', 'ug', 'μg', 'ng', 'pg'."
            )
        )

    return None


def _check_subject_sex_defaults(sex: str) -> Optional[InspectorMessage]:
    """Check if the subject sex has been specified properly for the C. elegans species."""
    if sex not in ("M", "F", "O", "U"):
        return InspectorMessage(
            message="Subject.sex should be one of: 'M' (male), 'F' (female), 'O' (other), or 'U' (unknown)."
        )

    return None


def _check_subject_sex_c_elegans(sex: str) -> Optional[InspectorMessage]:
    """Check if the subject sex has been specified properly for the C. elegans species."""
    if sex not in ("XO", "XX"):
        return InspectorMessage(
            message=(
                "For C. elegans, Subject.sex should be 'XO' (male) or 'XX' (hermaphrodite), "
                "or 'O' with 'XO' or 'XX' in `c_elegans_sex` (CElegansSubject of ndx-subjects)."
            )
        )

    return None


@register_check(importance=Importance.CRITICAL, neurodata_type=Subject)
def check_subject_sex(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if the subject sex has been specified and ensure that it has has the correct form depending on the species.

    Best Practice: :ref:`best_practice_subject_sex`
    """
    # CElegansSubject of the ndx-subjects extension fixes `sex` to "O" and records
    # XX (hermaphrodite) or XO (male) in a separate `c_elegans_sex` field
    if getattr(subject, "c_elegans_sex", None) in ("XO", "XX") and subject.sex in (None, "", "O"):
        return None
    if subject and not subject.sex:
        return InspectorMessage(message="Subject.sex is missing.")
    if subject.species in ("Caenorhabditis elegans", "C. elegans"):
        return _check_subject_sex_c_elegans(sex=subject.sex)
    else:
        return _check_subject_sex_defaults(sex=subject.sex)

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=Subject)
def check_subject_species_exists(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if the subject species has been specified.

    Best Practice: :ref:`best_practice_subject_species`
    """
    if not subject.species:
        return InspectorMessage(message="Subject species is missing.")

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=Subject)
def check_subject_species_form(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if the subject species follows latin binomial form or is a link to an NCBI taxonomy in the form of a Term IRI.

    The Term IRI can be found at the https://ontobee.org/ database.

    Best Practice: :ref:`best_practice_subject_species`
    """
    if subject.species and not re.fullmatch(species_form_regex, subject.species):
        return InspectorMessage(
            message=(
                f"Subject species '{subject.species}' should either be in Latin binomial form (e.g., 'Mus musculus' and "
                "'Homo sapiens') or be a NCBI taxonomy link (e.g., 'http://purl.obolibrary.org/obo/NCBITaxon_280675')."
            ),
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=Subject)
def check_subject_species_misspelling(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if the subject species looks like a misspelling of a species that is common on the DANDI Archive.

    Best Practice: :ref:`best_practice_subject_species`
    """
    species = subject.species
    if not species or species in COMMON_SPECIES:
        return None
    if not re.fullmatch(species_form_regex, species):  # already reported by check_subject_species_form
        return None

    # The cutoff is above the similarity of real relatives, such as "Caenorhabditis latens" to "Caenorhabditis elegans"
    close_matches = get_close_matches(species, COMMON_SPECIES, n=1, cutoff=0.9)
    if close_matches:
        return InspectorMessage(
            message=f"Subject species '{species}' may be misspelled. Did you mean '{close_matches[0]}'?"
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=ProcessingModule)
def check_processing_module_name(processing_module: ProcessingModule) -> Optional[InspectorMessage]:
    """Check if the name of a processing module is of a valid modality."""
    if processing_module.name not in PROCESSING_MODULE_CONFIG:
        return InspectorMessage(
            message=(
                f"Processing module is named {processing_module.name}. It is recommended to use the "
                f"schema module names: {', '.join(PROCESSING_MODULE_CONFIG)}"
            )
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=NWBFile)
def check_session_id_no_slashes(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """
    Check if session_id contains slash characters, which can cause problems when constructing paths in DANDI.

    Best Practice: :ref:`best_practice_session_id`
    """
    if nwbfile.session_id and "/" in nwbfile.session_id:
        return InspectorMessage(
            message=(
                f"The session_id '{nwbfile.session_id}' contains slash character(s) '/', which can cause problems "
                f"when constructing paths in DANDI. Please replace slashes with another character (e.g., '-' or '_')."
            )
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=Subject)
def check_subject_id_no_slashes(subject: Subject) -> Optional[InspectorMessage]:
    """
    Check if subject_id contains slash characters, which can cause problems when constructing paths in DANDI.

    Best Practice: :ref:`best_practice_subject_id`
    """
    if subject.subject_id and "/" in subject.subject_id:
        return InspectorMessage(
            message=(
                f"The subject_id '{subject.subject_id}' contains slash character(s) '/', which can cause problems "
                f"when constructing paths in DANDI. Please replace slashes with another character (e.g., '-' or '_')."
            )
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=NWBFile)
def check_file_extension(nwbfile: NWBFile) -> Optional[InspectorMessage]:
    """
    Check if the file extension contains ".nwb".
    If a backend storage type is specified, check that it matches the backend storage type.

    NWB files should use appropriate extensions based on their backend:
    - .nwb (minimum recommendation), .nwb.h5 (HDF5), or .nwb.zarr (Zarr)

    Best Practice: :ref:`best_practice_file_extension`
    """
    file_path = get_nwbfile_path_from_internal_object(nwbfile)

    # Only perform the check if we can determine the file path
    if file_path is not None:
        file_extension = "".join(Path(file_path).suffixes)  # Concatenate all suffixes for multi-part extensions
        all_valid_extensions = [".nwb", ".nwb.h5", ".nwb.zarr"]

        read_io = nwbfile.get_read_io()
        if isinstance(read_io, NWBHDF5IO):
            valid_extensions = [".nwb", ".nwb.h5"]
            backend = "HDF5"
        elif _HAS_HDMF_ZARR and isinstance(read_io, NWBZarrIO):
            valid_extensions = [".nwb", ".nwb.zarr"]
            backend = "Zarr"
        else:
            valid_extensions = all_valid_extensions
            backend = ""

        # check the extension ends with .nwb or .nwb.h5/.nwb.zarr
        msg = (
            f"The file extension '{file_extension}' does not follow the recommended naming convention. "
            f"{backend} NWB files should use one of the following file name extensions: {', '.join(valid_extensions)}."
        )
        if not any(file_extension.endswith(pattern) for pattern in valid_extensions):
            return InspectorMessage(message=msg)

        # check the extension matches the backend storage type
        invalid_extensions = set(all_valid_extensions) - set(valid_extensions)
        if any(file_extension.endswith(pattern) for pattern in invalid_extensions):
            return InspectorMessage(message=msg)

    return None
