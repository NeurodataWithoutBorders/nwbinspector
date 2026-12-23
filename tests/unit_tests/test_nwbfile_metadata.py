import importlib.util
import tempfile
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pynwb import NWBHDF5IO, NWBFile, ProcessingModule
from pynwb.file import Subject

HAS_HDMF_ZARR = importlib.util.find_spec("hdmf_zarr") is not None
if HAS_HDMF_ZARR:
    from hdmf_zarr import NWBZarrIO
else:
    NWBZarrIO = None

from nwbinspector import Importance, InspectorMessage
from nwbinspector.checks import (
    check_doi_publications,
    check_experiment_description,
    check_experimenter_exists,
    check_experimenter_form,
    check_file_extension,
    check_institution,
    check_keywords,
    check_processing_module_name,
    check_publication_list_format,
    check_session_id_no_slashes,
    check_session_start_time_future_date,
    check_session_start_time_old_date,
    check_subject_age,
    check_subject_age_reference,
    check_subject_exists,
    check_subject_id_exists,
    check_subject_id_no_slashes,
    check_subject_proper_age_range,
    check_subject_sex,
    check_subject_species_exists,
    check_subject_species_form,
    check_subject_species_misspelling,
    check_subject_weight,
)
from nwbinspector.checks._nwbfile_metadata import (
    COMMON_SPECIES,
    PROCESSING_MODULE_CONFIG,
)
from nwbinspector.testing import make_minimal_nwbfile

minimal_nwbfile = make_minimal_nwbfile()


def test_check_session_start_time_old_date_pass():
    assert check_session_start_time_old_date(minimal_nwbfile) is None


def test_check_session_start_time_old_date_fail():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime(1970, 1, 1, 0, 0, 0, 0, timezone.utc),
    )
    assert check_session_start_time_old_date(nwbfile) == InspectorMessage(
        message="The session_start_time (1970-01-01 00:00:00+00:00) may not be set to the true date of the recording.",
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_session_start_time_old_date",
        object_type="NWBFile",
        object_name="root",
        location="/",
    )


def test_check_session_start_time_future_date_pass():
    nwbfile = NWBFile(
        session_description="", identifier=str(uuid4()), session_start_time=datetime(2010, 1, 1).astimezone()
    )
    assert check_session_start_time_future_date(nwbfile) is None


def test_check_session_start_time_future_date_fail():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime(2030, 1, 1, 0, 0, 0, 0, timezone.utc),
    )
    assert check_session_start_time_future_date(nwbfile) == InspectorMessage(
        message="The session_start_time (2030-01-01 00:00:00+00:00) is set to a future date and time.",
        importance=Importance.CRITICAL,
        check_function_name="check_session_start_time_future_date",
        object_type="NWBFile",
        object_name="root",
        location="/",
    )


def test_check_experimenter_exists_pass():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        experimenter=["Last, First"],
    )
    assert check_experimenter_exists(nwbfile) is None


def test_check_experimenter_exists_bytestring_pass():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        experimenter=[b"Last, First"],
    )
    assert check_experimenter_exists(nwbfile) is None


def test_check_experimenter_exists_fail():
    assert check_experimenter_exists(minimal_nwbfile) == InspectorMessage(
        message="Experimenter is missing.",
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_experimenter_exists",
        object_type="NWBFile",
        object_name="root",
        location="/",
    )


def test_check_experimenter_form_pass():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        experimenter=["Last, First"],
    )
    assert check_experimenter_form(nwbfile=nwbfile) is None


def test_check_experimenter_form_bytestring_pass():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        experimenter=[b"Last, First"],
    )
    assert check_experimenter_form(nwbfile=nwbfile) is None


def test_check_experimenter_form_fail():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        experimenter=["First Middle Last"],
    )
    assert check_experimenter_form(nwbfile=nwbfile) == [
        InspectorMessage(
            message=(
                "The name of experimenter 'First Middle Last' does not match any of the accepted DANDI forms: "
                "'LastName, Firstname', 'LastName, FirstName MiddleInitial.' or 'LastName, FirstName, MiddleName'."
            ),
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_experimenter_form",
            object_type="NWBFile",
            object_name="root",
            location="/",
        )
    ]


def test_check_experiment_description():
    assert check_experiment_description(minimal_nwbfile) == InspectorMessage(
        message="Experiment description is missing.",
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_experiment_description",
        object_type="NWBFile",
        object_name="root",
        location="/",
    )


def test_check_institution():
    assert check_institution(minimal_nwbfile) == InspectorMessage(
        message="Metadata /general/institution is missing.",
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_institution",
        object_type="NWBFile",
        object_name="root",
        location="/",
    )


def test_check_keywords_pass():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        keywords=["foo", "bar"],
    )
    assert check_keywords(nwbfile) is None


def test_check_keywords_fail():
    assert check_keywords(minimal_nwbfile) == InspectorMessage(
        message="Metadata /general/keywords is missing.",
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_keywords",
        object_type="NWBFile",
        object_name="root",
        location="/",
    )


def test_check_doi_publications_pass():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=["doi:", "http://dx.doi.org/", "https://doi.org/"],
    )
    assert check_doi_publications(nwbfile) is None


def test_check_doi_publications_bytestring_pass():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=[b"doi:", b"http://dx.doi.org/", b"https://doi.org/"],
    )
    assert check_doi_publications(nwbfile) is None


def test_check_doi_publications_fail():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=["wrong"],
    )
    assert check_doi_publications(nwbfile) == [
        InspectorMessage(
            message=(
                "Metadata /general/related_publications 'wrong' does not start with 'doi: ###' and is not an external "
                "'doi' link."
            ),
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_doi_publications",
            object_type="NWBFile",
            object_name="root",
            location="/",
        )
    ]


def test_check_doi_publications_multiple_fail():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=["wrong1", "wrong2"],
    )
    assert check_doi_publications(nwbfile) == [
        InspectorMessage(
            message=(
                "Metadata /general/related_publications 'wrong1' does not start with 'doi: ###' and is not an external "
                "'doi' link."
            ),
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_doi_publications",
            object_type="NWBFile",
            object_name="root",
            location="/",
        ),
        InspectorMessage(
            message=(
                "Metadata /general/related_publications 'wrong2' does not start with 'doi: ###' and is not an external "
                "'doi' link."
            ),
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_doi_publications",
            object_type="NWBFile",
            object_name="root",
            location="/",
        ),
    ]


def test_check_publication_list_format_pass():
    """Test that properly formatted publications pass the check."""
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=["https://doi.org/10.1234/abc", "https://doi.org/10.5678/def"],
    )
    assert check_publication_list_format(nwbfile) is None


def test_check_publication_list_format_pass_single_comma_in_title():
    """Test that a single publication with a comma in the title passes (not multiple DOIs)."""
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=["Some publication title, with comma"],
    )
    assert check_publication_list_format(nwbfile) is None


def test_check_publication_list_format_pass_no_publications():
    """Test that no related_publications passes the check."""
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
    )
    assert check_publication_list_format(nwbfile) is None


def test_check_publication_list_format_fail_comma_separated_doi_urls():
    """Test detection of comma-separated DOI URLs in a single entry."""
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=["https://doi.org/10.1234/abc,https://doi.org/10.5678/def"],
    )
    assert check_publication_list_format(nwbfile) == [
        InspectorMessage(
            message=(
                "Metadata /general/related_publications contains a comma-separated list "
                "'https://doi.org/10.1234/abc,https://doi.org/10.5678/def'. "
                "Each publication should be a separate entry in the list, not combined in a single string."
            ),
            importance=Importance.BEST_PRACTICE_VIOLATION,
            check_function_name="check_publication_list_format",
            object_type="NWBFile",
            object_name="root",
            location="/",
        )
    ]


def test_check_publication_list_format_fail_comma_separated_doi_prefix():
    """Test detection of comma-separated DOI prefixes in a single entry."""
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=["doi:10.1234/abc, doi:10.5678/def"],
    )
    assert check_publication_list_format(nwbfile) == [
        InspectorMessage(
            message=(
                "Metadata /general/related_publications contains a comma-separated list "
                "'doi:10.1234/abc, doi:10.5678/def'. "
                "Each publication should be a separate entry in the list, not combined in a single string."
            ),
            importance=Importance.BEST_PRACTICE_VIOLATION,
            check_function_name="check_publication_list_format",
            object_type="NWBFile",
            object_name="root",
            location="/",
        )
    ]


def test_check_publication_list_format_bytestring_fail():
    """Test that bytestrings are properly decoded and checked."""
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        related_publications=[b"https://doi.org/10.1234/abc,https://doi.org/10.5678/def"],
    )
    assert check_publication_list_format(nwbfile) == [
        InspectorMessage(
            message=(
                "Metadata /general/related_publications contains a comma-separated list "
                "'https://doi.org/10.1234/abc,https://doi.org/10.5678/def'. "
                "Each publication should be a separate entry in the list, not combined in a single string."
            ),
            importance=Importance.BEST_PRACTICE_VIOLATION,
            check_function_name="check_publication_list_format",
            object_type="NWBFile",
            object_name="root",
            location="/",
        )
    ]


def test_check_subject_sex():
    nwbfile = NWBFile(session_description="", identifier=str(uuid4()), session_start_time=datetime.now().astimezone())
    nwbfile.subject = Subject(subject_id="001")

    assert check_subject_sex(subject=nwbfile.subject) == InspectorMessage(
        message="Subject.sex is missing.",
        importance=Importance.CRITICAL,
        check_function_name="check_subject_sex",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_sex_wrong_value():
    subject = Subject(subject_id="001", sex="Female")

    assert check_subject_sex(subject=subject) == InspectorMessage(
        message="Subject.sex should be one of: 'M' (male), 'F' (female), 'O' (other), or 'U' (unknown).",
        importance=Importance.CRITICAL,
        check_function_name="check_subject_sex",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_sex_caenorhabditis_elegans_default_sex():
    subject = Subject(subject_id="001", species="Caenorhabditis elegans", sex="F")

    assert check_subject_sex(subject=subject) == InspectorMessage(
        message=(
            "For C. elegans, Subject.sex should be 'XO' (male) or 'XX' (hermaphrodite), "
            "or 'O' with 'XO' or 'XX' in `c_elegans_sex` (CElegansSubject of ndx-subjects)."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_sex",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_sex_c_elegans_default_sex():
    subject = Subject(subject_id="001", species="C. elegans", sex="F")

    assert check_subject_sex(subject=subject) == InspectorMessage(
        message=(
            "For C. elegans, Subject.sex should be 'XO' (male) or 'XX' (hermaphrodite), "
            "or 'O' with 'XO' or 'XX' in `c_elegans_sex` (CElegansSubject of ndx-subjects)."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_sex",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_sex_c_elegans_xo_sex():
    subject = Subject(subject_id="001", species="C. elegans", sex="XO")

    assert check_subject_sex(subject) is None


def test_check_subject_sex_c_elegans_xx_sex():
    subject = Subject(subject_id="001", species="C. elegans", sex="XX")

    assert check_subject_sex(subject) is None


class _CElegansSubject(Subject):
    """Stand-in for CElegansSubject of ndx-subjects, which adds a ``c_elegans_sex`` field."""

    def __init__(self, c_elegans_sex=None, **kwargs):
        super().__init__(**kwargs)
        self.c_elegans_sex = c_elegans_sex


@pytest.mark.parametrize("sex", ["O", None])
@pytest.mark.parametrize("c_elegans_sex", ["XX", "XO"])
def test_check_subject_sex_c_elegans_ndx_subjects(sex, c_elegans_sex):
    subject = _CElegansSubject(subject_id="001", species="Caenorhabditis elegans", sex=sex, c_elegans_sex=c_elegans_sex)

    assert check_subject_sex(subject) is None


def test_check_subject_sex_c_elegans_ndx_subjects_invalid():
    subject = _CElegansSubject(subject_id="001", species="Caenorhabditis elegans", sex="O", c_elegans_sex="F")

    assert check_subject_sex(subject=subject) == InspectorMessage(
        message=(
            "For C. elegans, Subject.sex should be 'XO' (male) or 'XX' (hermaphrodite), "
            "or 'O' with 'XO' or 'XX' in `c_elegans_sex` (CElegansSubject of ndx-subjects)."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_sex",
        object_type="_CElegansSubject",
        object_name="subject",
        location="/general/subject",
    )


def test_pass_check_subject_age_with_dob():
    subject = Subject(subject_id="001", sex="F", date_of_birth=datetime.now().astimezone())
    assert check_subject_age(subject) is None


def test_check_subject_age_missing():
    subject = Subject(subject_id="001")
    assert check_subject_age(subject) == InspectorMessage(
        message="Subject is missing age and date_of_birth. Please specify at least one of these fields.",
        importance=Importance.CRITICAL,
        check_function_name="check_subject_age",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_age_iso8601_pass():
    subject = Subject(subject_id="001", age="P1D")
    assert check_subject_age(subject) is None


def test_check_subject_age_iso8601_fail():
    subject = Subject(subject_id="001", age="9 months")
    assert check_subject_age(subject) == InspectorMessage(
        message=(
            "Subject age, '9 months', does not follow ISO 8601 duration format, e.g. 'P2Y' for 2 years "
            "or 'P23W' for 23 weeks. You may also specify a range using a '/' separator, e.g., 'P1D/P3D' for an "
            "age range somewhere from 1 to 3 days. If you cannot specify the upper bound of the range, "
            "you may leave the right side blank, e.g., 'P90Y/' means 90 years old or older."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_age",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_age_iso8601_range_pass_1():
    subject = Subject(subject_id="001", age="P1D/P3D")
    assert check_subject_age(subject) is None


def test_check_subject_age_iso8601_range_pass_2():
    subject = Subject(subject_id="001", age="P1D/")
    assert check_subject_age(subject) is None


def test_check_subject_age_iso8601_range_pass_3():
    subject = Subject(subject_id="001", age="/P3D")
    assert check_subject_age(subject) is None


def test_check_subject_age_iso8601_range_pass_4():
    subject = Subject(subject_id="001", age="/")
    assert check_subject_age(subject) is None


def test_check_subject_age_iso8601_range_fail_1():
    subject = Subject(subject_id="001", age="9 months/12 months")
    assert check_subject_age(subject) == InspectorMessage(
        message=(
            "Subject age, '9 months/12 months', does not follow ISO 8601 duration format, e.g. 'P2Y' for 2 years "
            "or 'P23W' for 23 weeks. You may also specify a range using a '/' separator, e.g., 'P1D/P3D' for an "
            "age range somewhere from 1 to 3 days. If you cannot specify the upper bound of the range, "
            "you may leave the right side blank, e.g., 'P90Y/' means 90 years old or older."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_age",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_age_iso8601_range_fail_2():
    subject = Subject(subject_id="001", age="9 months/")
    assert check_subject_age(subject) == InspectorMessage(
        message=(
            "Subject age, '9 months/', does not follow ISO 8601 duration format, e.g. 'P2Y' for 2 years "
            "or 'P23W' for 23 weeks. You may also specify a range using a '/' separator, e.g., 'P1D/P3D' for an "
            "age range somewhere from 1 to 3 days. If you cannot specify the upper bound of the range, "
            "you may leave the right side blank, e.g., 'P90Y/' means 90 years old or older."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_age",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_age_iso8601_range_fail_multiple_slashes():
    """A malformed range with more than one slash should produce the usual message rather than raise."""
    subject = Subject(subject_id="001", age="P1D/P2D/P3D")
    assert check_subject_age(subject) == InspectorMessage(
        message=(
            "Subject age, 'P1D/P2D/P3D', does not follow ISO 8601 duration format, e.g. 'P2Y' for 2 years "
            "or 'P23W' for 23 weeks. You may also specify a range using a '/' separator, e.g., 'P1D/P3D' for an "
            "age range somewhere from 1 to 3 days. If you cannot specify the upper bound of the range, "
            "you may leave the right side blank, e.g., 'P90Y/' means 90 years old or older."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_age",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_proper_age_range_pass_multiple_slashes():
    """The format problem is reported by check_subject_age, so this check should stay quiet and not raise."""
    subject = Subject(subject_id="001", age="P1D/P2D/P3D")
    assert check_subject_proper_age_range(subject) is None


def test_check_subject_proper_age_range_pass():
    subject = Subject(subject_id="001", age="P1D/P3D")
    assert check_subject_proper_age_range(subject) is None


def test_check_subject_proper_age_range_fail():
    subject = Subject(subject_id="001", age="P3D/P1D")
    assert check_subject_proper_age_range(subject) == InspectorMessage(
        message=(
            "The durations of the Subject age range, 'P3D/P1D', are not strictly increasing. "
            "The upper (right) bound should be a longer duration than the lower (left) bound."
        ),
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_subject_proper_age_range",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_age_with_years():
    subject = Subject(subject_id="001", age="P1Y/P2Y")
    assert check_subject_age(subject) is None


def test_check_subject_age_with_years_fail():
    subject = Subject(subject_id="001", age="P2Y/P1Y")
    assert check_subject_proper_age_range(subject) == InspectorMessage(
        message=(
            "The durations of the Subject age range, 'P2Y/P1Y', are not strictly increasing. "
            "The upper (right) bound should be a longer duration than the lower (left) bound."
        ),
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_subject_proper_age_range",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_age_reference_default_pass():
    subject = Subject(subject_id="001", age="P1D")
    assert check_subject_age_reference(subject) is None


def test_check_subject_age_reference_birth_pass():
    subject = Subject(subject_id="001", age="P1D", age__reference="birth")
    assert check_subject_age_reference(subject) is None


def test_check_subject_age_reference_gestational_pass():
    subject = Subject(subject_id="001", age="P1D", age__reference="gestational")
    assert check_subject_age_reference(subject) is None


def test_check_subject_age_reference_none_pass():
    # Files written before age__reference existed (or by other tools) may have no reference set.
    subject = Subject(subject_id="001", age="P1D")
    subject.fields["age__reference"] = None
    assert check_subject_age_reference(subject) is None


def test_check_subject_age_reference_fail():
    # PyNWB rejects invalid references at construction time, so emulate a file written by another
    # tool with an unsupported value by overriding the field after construction.
    subject = Subject(subject_id="001", age="P1D")
    subject.fields["age__reference"] = "conception"
    assert check_subject_age_reference(subject) == InspectorMessage(
        message=("Subject age reference, 'conception', is not one of the valid options (['birth', 'gestational'])."),
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_subject_age_reference",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_pass_check_subject_species_exists():
    subject = Subject(subject_id="001", species="Homo sapiens")
    assert check_subject_species_exists(subject) is None


def test_check_subject_species_missing():
    subject = Subject(subject_id="001")
    assert check_subject_species_exists(subject) == InspectorMessage(
        message="Subject species is missing.",
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_subject_species_exists",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def check_subject_species_latin_binomial_pass():
    subject = Subject(subject_id="001", species="Homo sapiens")
    assert check_subject_species_form(subject) is None


def check_subject_species_ncbi_pass():
    subject = Subject(subject_id="001", species="http://purl.obolibrary.org/obo/NCBITaxon_7954")
    assert check_subject_species_form(subject) is None


def test_check_subject_species_not_binomial():
    subject = Subject(subject_id="001", species="Human")

    assert check_subject_species_form(subject) == InspectorMessage(
        message=(
            "Subject species 'Human' should either be in Latin binomial form (e.g., 'Mus musculus' and "
            "'Homo sapiens') or be a NCBI taxonomy link (e.g., 'http://purl.obolibrary.org/obo/NCBITaxon_280675')."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_subject_species_form",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_species_c_elegans():
    subject = Subject(subject_id="001", species="C. elegans")

    assert check_subject_species_form(subject) == InspectorMessage(
        message=(
            "Subject species 'C. elegans' should either be in Latin binomial form (e.g., 'Mus musculus' and "
            "'Homo sapiens') or be a NCBI taxonomy link (e.g., 'http://purl.obolibrary.org/obo/NCBITaxon_280675')."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_subject_species_form",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


@pytest.mark.parametrize(
    "species, expected",
    [
        ("Muus musculus", "Mus musculus"),
        ("Mus muscullus", "Mus musculus"),
        ("Mus musclus", "Mus musculus"),
        ("Rattus norvegicis", "Rattus norvegicus"),
        ("Homo sapien", "Homo sapiens"),
        ("Macacca mulatta", "Macaca mulatta"),
        ("Macaca fasicularis", "Macaca fascicularis"),
        ("Macaca nemistrina", "Macaca nemestrina"),
        ("Cricetulus grisius", "Cricetulus griseus"),
        ("Danio reiro", "Danio rerio"),
        ("Drosophila melangaster", "Drosophila melanogaster"),
        ("Caenorhabditis elegens", "Caenorhabditis elegans"),
    ],
)
def test_check_subject_species_misspelling_fail(species, expected):
    subject = Subject(subject_id="001", species=species)

    assert check_subject_species_misspelling(subject) == InspectorMessage(
        message=f"Subject species '{species}' may be misspelled. Did you mean '{expected}'?",
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_subject_species_misspelling",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


@pytest.mark.parametrize(
    "species",
    [
        *COMMON_SPECIES,
        "Bos gaurus",  # would be reported if "Bos taurus" were in the list
        # real species with names similar to a common one
        "Caenorhabditis dolens",
        "Caenorhabditis latens",
        "Danio kerri",
        "Drosophila melanosoma",
        "Macaca fuscata",
        "Mus musculoides",
        "Mus spretus",
        "http://purl.obolibrary.org/obo/NCBITaxon_10090",
        "mus musculus",  # reported by check_subject_species_form
        None,  # reported by check_subject_species_exists
    ],
)
def test_check_subject_species_misspelling_pass(species):
    subject = Subject(subject_id="001", species=species)
    assert check_subject_species_misspelling(subject) is None


def test_pass_check_subject_age():
    subject = Subject(subject_id="001", age="P9M")
    assert check_subject_age(subject) is None


def test_check_subject_exists():
    assert check_subject_exists(minimal_nwbfile) == InspectorMessage(
        message="Subject is missing.",
        importance=Importance.CRITICAL,
        check_function_name="check_subject_exists",
        object_type="NWBFile",
        object_name="root",
        location="/",
    )


def test_pass_check_subject_exists():
    nwbfile = NWBFile(session_description="", identifier=str(uuid4()), session_start_time=datetime.now().astimezone())
    nwbfile.subject = Subject(subject_id="001")
    assert check_subject_exists(nwbfile) is None


def test_check_subject_id_exists():
    subject = Subject(sex="F")
    assert check_subject_id_exists(subject) == InspectorMessage(
        message="subject_id is missing.",
        importance=Importance.CRITICAL,
        check_function_name="check_subject_id_exists",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_pass_check_subject_id_exist():
    subject = Subject(subject_id="001", sex="Male")
    assert check_subject_id_exists(subject) is None


def test_check_processing_module_name():
    processing_module = ProcessingModule(name="test", description="desc")
    assert check_processing_module_name(processing_module) == InspectorMessage(
        message=(
            f"Processing module is named test. It is recommended to use the schema "
            f"module names: {', '.join(PROCESSING_MODULE_CONFIG)}"
        ),
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_processing_module_name",
        object_type="ProcessingModule",
        object_name="test",
        location="/",
    )


def test_pass_check_processing_module_name():
    processing_module = ProcessingModule(name="ecephys", description="desc")
    assert check_processing_module_name(processing_module) is None


def test_pass_check_session_id_no_slashes():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        session_id="session001",
    )
    assert check_session_id_no_slashes(nwbfile) is None


def test_check_session_id_with_slashes():
    nwbfile = NWBFile(
        session_description="",
        identifier=str(uuid4()),
        session_start_time=datetime.now().astimezone(),
        session_id="session/001",
    )
    assert check_session_id_no_slashes(nwbfile) == InspectorMessage(
        message=(
            "The session_id 'session/001' contains slash character(s) '/', which can cause problems "
            "when constructing paths in DANDI. Please replace slashes with another character (e.g., '-' or '_')."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_session_id_no_slashes",
        object_type="NWBFile",
        object_name="root",
        location="/",
    )


def test_pass_check_subject_id_no_slashes():
    subject = Subject(subject_id="subject001")
    assert check_subject_id_no_slashes(subject) is None


def test_check_subject_id_with_slashes():
    subject = Subject(subject_id="subject/001")
    assert check_subject_id_no_slashes(subject) == InspectorMessage(
        message=(
            "The subject_id 'subject/001' contains slash character(s) '/', which can cause problems "
            "when constructing paths in DANDI. Please replace slashes with another character (e.g., '-' or '_')."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_subject_id_no_slashes",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


@pytest.mark.skipif(not HAS_HDMF_ZARR, reason="hdmf-zarr is not installed")
def test_check_file_extension_pass():
    """Test that valid HDF5 extensions pass the check."""
    extension_dict = {".nwb": NWBHDF5IO, ".nwb.h5": NWBHDF5IO, ".nwb.zarr": NWBZarrIO}

    for ext, io_class in extension_dict.items():
        if isinstance(io_class, NWBZarrIO):
            tmp_path = tempfile.TemporaryDirectory(suffix=ext).name
        else:
            tmp_path = tempfile.NamedTemporaryFile(suffix=ext).name

        nwbfile = make_minimal_nwbfile()
        with io_class(str(tmp_path), mode="w") as io:
            io.write(nwbfile)

        with io_class(str(tmp_path), mode="r") as io:
            read_nwbfile = io.read()
            assert check_file_extension(read_nwbfile) is None


@pytest.mark.skipif(not HAS_HDMF_ZARR, reason="hdmf-zarr is not installed")
def test_check_file_extension_fail():
    """Test that invalid HDF5 extensions fail the check."""
    invalid_extension_dict = {".txt": NWBHDF5IO, ".nwb.zarr": NWBHDF5IO, ".nwb.h5": NWBZarrIO}

    for ext, io_class in invalid_extension_dict.items():
        if isinstance(io_class, NWBZarrIO):
            tmp_path = tempfile.TemporaryDirectory(suffix=ext).name
        else:
            tmp_path = tempfile.NamedTemporaryFile(suffix=ext).name

        nwbfile = make_minimal_nwbfile()
        with io_class(str(tmp_path), mode="w") as io:
            io.write(nwbfile)

        with io_class(str(tmp_path), mode="r") as io:
            read_nwbfile = io.read()
            result = check_file_extension(read_nwbfile)
            msg = f"The file extension '{ext}' does not follow the recommended naming convention."
            assert msg in result.message


def test_check_subject_weight_pass():
    """Test that valid weight formats pass the check."""
    valid_weights = ["2.3 kg", "25 kg", "0.5 kg", "100 g"]
    for weight in valid_weights:
        subject = Subject(subject_id="001", weight=weight)
        assert check_subject_weight(subject) is None, f"Weight '{weight}' should pass the check"


def test_check_subject_weight_none():
    """Test that None weight passes the check (weight is optional)."""
    subject = Subject(subject_id="001")
    assert check_subject_weight(subject) is None


def test_check_subject_weight_fail_no_unit():
    """Test that weight without unit fails the check."""
    subject = Subject(subject_id="001", weight="25")
    assert check_subject_weight(subject) == InspectorMessage(
        message=(
            "Subject weight '25' does not follow the expected form '[numeric] [unit]'. "
            "For example, '2.3 kg'. Without a unit, the weight is ambiguous. "
            "Valid units are: 'kg', 'g', 'mg', 'ug', 'μg', 'ng', 'pg'."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_weight",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_weight_fail_multiple_decimals():
    """Test that weight with multiple decimal points fails the check."""
    subject = Subject(subject_id="001", weight="2.3.4 kg")
    assert check_subject_weight(subject) == InspectorMessage(
        message=(
            "Subject weight '2.3.4 kg' does not follow the expected form '[numeric] [unit]'. "
            "For example, '2.3 kg'. Without a unit, the weight is ambiguous. "
            "Valid units are: 'kg', 'g', 'mg', 'ug', 'μg', 'ng', 'pg'."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_weight",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_weight_fail_text_only():
    """Test that weight with only text fails the check."""
    subject = Subject(subject_id="001", weight="heavy")
    assert check_subject_weight(subject) == InspectorMessage(
        message=(
            "Subject weight 'heavy' does not follow the expected form '[numeric] [unit]'. "
            "For example, '2.3 kg'. Without a unit, the weight is ambiguous. "
            "Valid units are: 'kg', 'g', 'mg', 'ug', 'μg', 'ng', 'pg'."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_weight",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )


def test_check_subject_weight_fail_no_space():
    """Test that weight without space between number and unit fails the check."""
    subject = Subject(subject_id="001", weight="25kg")
    assert check_subject_weight(subject) == InspectorMessage(
        message=(
            "Subject weight '25kg' does not follow the expected form '[numeric] [unit]'. "
            "For example, '2.3 kg'. Without a unit, the weight is ambiguous. "
            "Valid units are: 'kg', 'g', 'mg', 'ug', 'μg', 'ng', 'pg'."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_subject_weight",
        object_type="Subject",
        object_name="subject",
        location="/general/subject",
    )
