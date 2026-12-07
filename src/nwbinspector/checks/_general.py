"""Check functions that examine any general neurodata_type with the available attributes."""

from typing import Optional

from .._registration import Importance, InspectorMessage, register_check

COMMON_DESCRIPTION_PLACEHOLDERS = ["no description", "no desc", "none", "placeholder"]


@register_check(importance=Importance.CRITICAL, neurodata_type=None)
def check_name_slashes(neurodata_object: object) -> Optional[InspectorMessage]:
    """Check if an object name contains a forward or backward slash."""
    if hasattr(neurodata_object, "name") and any((x in neurodata_object.name for x in ["/", "\\"])):
        return InspectorMessage(message="Object name contains slashes.")

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=None)
def check_name_colons(neurodata_object: object) -> Optional[InspectorMessage]:
    """Check if an object name contains a colon."""
    if hasattr(neurodata_object, "name") and ":" in neurodata_object.name:
        return InspectorMessage(message="Object name contains colons.")

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=None)
def check_name_placeholder(neurodata_object: object) -> Optional[InspectorMessage]:
    """Check if an object name contains the word 'placeholder', in any case."""
    if hasattr(neurodata_object, "name") and "placeholder" in neurodata_object.name.lower():
        return InspectorMessage(
            message=(
                f"Object name ('{neurodata_object.name}') indicates a placeholder. Please replace it with an "
                f"appropriately annotated {type(neurodata_object).__name__}."
            )
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=None)
def check_description(neurodata_object: object) -> Optional[InspectorMessage]:
    """
    Check if the description is a not missing or a placeholder.

    Best Practice: :ref:`best_practice_placeholders`
    """
    if not hasattr(neurodata_object, "description"):
        return None

    description = neurodata_object.description
    if description is not None and type(description) is not str:
        return None
    if description is None or description.strip(" ") == "":
        return InspectorMessage(message="Description is missing.")
    if description.lower().strip(".") in COMMON_DESCRIPTION_PLACEHOLDERS:
        return InspectorMessage(message=f"Description ('{description}') is a placeholder.")

    return None
