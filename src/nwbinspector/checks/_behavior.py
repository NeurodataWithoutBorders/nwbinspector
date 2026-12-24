"""Checks for types belonging to the pynwb.behavior module."""

from typing import Iterable, Optional

import numpy as np
from pynwb.behavior import CompassDirection, SpatialSeries

from .._registration import Importance, InspectorMessage, register_check
from ..utils import get_data_shape


@register_check(importance=Importance.CRITICAL, neurodata_type=SpatialSeries)
def check_spatial_series_dims(spatial_series: SpatialSeries) -> Optional[InspectorMessage]:
    """
    Check if a SpatialSeries has the correct dimensions.

    Best Practice: :ref:`best_practice_spatial_series_dimensionality`
    """
    data_shape = get_data_shape(spatial_series.data)
    if data_shape is not None and len(data_shape) > 1 and data_shape[1] > 3:
        return InspectorMessage(
            message="SpatialSeries should have 1 column (x), 2 columns (x, y), or 3 columns (x, y, z)."
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=CompassDirection)
def check_compass_direction_unit(compass_direction: CompassDirection) -> Optional[Iterable[InspectorMessage]]:
    """
    Check that SpatialSeries objects within CompassDirection objects have units 'degrees' or 'radians'.

    Best Practice: :ref:`best_practice_spatial_series_units`
    """
    for spatial_series in compass_direction.spatial_series.values():
        if spatial_series.unit not in ("degrees", "radians"):
            yield InspectorMessage(
                message=f"SpatialSeries objects inside a CompassDirection object should be angular and should have a "
                f"unit of 'degrees' or 'radians', but '{spatial_series.name}' has units '{spatial_series.unit}'."
            )

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=SpatialSeries)
def check_spatial_series_radians_magnitude(
    spatial_series: SpatialSeries, nelems: int = 200
) -> Optional[InspectorMessage]:
    """
    Check that SpatialSeries with units radians have data values between -2*pi and 2*pi.

    Best Practice: :ref:`best_practice_spatial_series_values`
    """
    if spatial_series.unit in ("radian", "radians"):
        data = np.asarray(spatial_series.data[:nelems])
        if np.any(data > (2 * np.pi)) or np.any(data < (-2 * np.pi)):
            return InspectorMessage(
                message="SpatialSeries with units of radians must have values between -2pi and 2pi."
            )

    return None


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=SpatialSeries)
def check_spatial_series_degrees_magnitude(
    spatial_series: SpatialSeries, nelems: int = 200
) -> Optional[InspectorMessage]:
    """
    Check that SpatialSeries with units of degrees have data values between -360 and 360.

    Best Practice: :ref:`best_practice_spatial_series_values`
    """
    if spatial_series.unit in ("degree", "degrees"):
        data = np.asarray(spatial_series.data[:nelems])
        if np.any(data > 360) or np.any(data < -360):
            return InspectorMessage(
                message="SpatialSeries with units of degrees must have values between -360 and 360."
            )

    return None


VALID_SPATIAL_SERIES_UNITS = {
    "meters",
    "centimeters",
    "millimeters",
    "micrometers",
    "degrees",
    "radians",
    "pixels",
    "n.a.",
}


@register_check(importance=Importance.BEST_PRACTICE_VIOLATION, neurodata_type=SpatialSeries)
def check_spatial_series_unit(spatial_series: SpatialSeries) -> Optional[InspectorMessage]:
    """
    Check that SpatialSeries.unit is a recognized spatial unit.

    Best Practice: :ref:`best_practice_spatial_series_general_units`
    """
    if spatial_series.get_ancestor("CompassDirection") is not None:
        return None

    if spatial_series.unit not in VALID_SPATIAL_SERIES_UNITS:
        return InspectorMessage(
            message=(
                f"SpatialSeries unit '{spatial_series.unit}' is not a valid spatial unit. "
                f"Valid units are: {', '.join(sorted(VALID_SPATIAL_SERIES_UNITS))}. "
                "If the unit is not known, use 'n.a.' (not available) as a placeholder."
            )
        )

    return None


@register_check(importance=Importance.BEST_PRACTICE_SUGGESTION, neurodata_type=SpatialSeries)
def check_spatial_series_meters_range(
    spatial_series: SpatialSeries, nelems: int = 200, max_range: float = 100.0
) -> Optional[InspectorMessage]:
    """
    Check that SpatialSeries with units of meters do not cover an implausibly large range.

    Best Practice: :ref:`best_practice_spatial_series_values`
    """
    if spatial_series.unit != "meters" or spatial_series.get_ancestor("CompassDirection") is not None:
        return None

    # Sample the whole series, since the animal may be still or not yet tracked at the start.
    step = max(1, len(spatial_series.data) // nelems)
    data = np.asarray(spatial_series.data[::step], dtype=float)
    data = data * spatial_series.conversion + spatial_series.offset
    if np.all(np.isnan(data)):
        return None

    # Leave out the lowest and highest 1% so that a few tracking glitches do not count.
    low, high = np.nanpercentile(data, [1, 99], axis=0)
    data_range = np.nanmax(high - low)
    if data_range > max_range:
        return InspectorMessage(
            message=(
                f"SpatialSeries has unit 'meters' but its values cover {data_range:.0f} m. "
                "Check that the unit and conversion are correct."
            )
        )

    return None
