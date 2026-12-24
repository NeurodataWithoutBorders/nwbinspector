import numpy as np
from pynwb.behavior import CompassDirection, SpatialSeries

from nwbinspector import Importance, InspectorMessage
from nwbinspector.checks import (
    check_compass_direction_unit,
    check_spatial_series_degrees_magnitude,
    check_spatial_series_dims,
    check_spatial_series_meters_range,
    check_spatial_series_radians_magnitude,
    check_spatial_series_unit,
)


def test_check_spatial_series_dims():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10, 4)),
        rate=3.0,
        reference_frame="reference_frame",
    )
    assert check_spatial_series_dims(spatial_series) == InspectorMessage(
        message="SpatialSeries should have 1 column (x), 2 columns (x, y), or 3 columns (x, y, z).",
        importance=Importance.CRITICAL,
        check_function_name="check_spatial_series_dims",
        object_type="SpatialSeries",
        object_name="SpatialSeries",
        location="/",
    )


def test_pass_check_spatial_series_dims():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10, 3)),
        rate=3.0,
        reference_frame="reference_frame",
    )

    assert check_spatial_series_dims(spatial_series) is None


def test_pass_check_spatial_series_dims_1d():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10,)),
        rate=3.0,
        reference_frame="reference_frame",
    )

    assert check_spatial_series_dims(spatial_series) is None


def test_trigger_check_compass_direction_unit():
    obj = CompassDirection(
        spatial_series=SpatialSeries(
            name="SpatialSeries",
            description="description",
            data=np.ones((10,)),
            rate=3.0,
            reference_frame="reference_frame",
        )
    )

    assert (
        check_compass_direction_unit(obj)[0].message == "SpatialSeries objects inside a CompassDirection object "
        "should be angular and should have a unit of 'degrees' or 'radians', but 'SpatialSeries' has units 'meters'."
    )


def test_pass_check_compass_direction_unit():
    for unit in ("radians", "degrees"):
        obj = CompassDirection(
            spatial_series=SpatialSeries(
                name="SpatialSeries",
                description="description",
                data=np.ones((10,)),
                rate=3.0,
                reference_frame="reference_frame",
                unit=unit,
            )
        )

        assert check_compass_direction_unit(obj) is None


def test_pass_check_spatial_series_degrees_magnitude():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10,)),
        rate=3.0,
        reference_frame="reference_frame",
        unit="degrees",
    )

    assert check_spatial_series_degrees_magnitude(spatial_series) is None


def test_check_spatial_series_degrees_magnitude():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10,)) * 400,
        rate=3.0,
        reference_frame="reference_frame",
        unit="degrees",
    )

    assert check_spatial_series_degrees_magnitude(spatial_series) == InspectorMessage(
        check_function_name="check_spatial_series_degrees_magnitude",
        message="SpatialSeries with units of degrees must have values between -360 and 360.",
        importance=Importance.BEST_PRACTICE_VIOLATION,
        object_name="SpatialSeries",
        location="/",
        object_type="SpatialSeries",
    )


def test_pass_check_spatial_series_radians_magnitude():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10,)),
        rate=3.0,
        reference_frame="reference_frame",
        unit="radians",
    )

    assert check_spatial_series_radians_magnitude(spatial_series) is None


def test_check_spatial_series_radians_magnitude():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10,)) * 400,
        rate=3.0,
        reference_frame="reference_frame",
        unit="radians",
    )

    assert check_spatial_series_radians_magnitude(spatial_series) == InspectorMessage(
        check_function_name="check_spatial_series_radians_magnitude",
        message="SpatialSeries with units of radians must have values between -2pi and 2pi.",
        importance=Importance.BEST_PRACTICE_VIOLATION,
        object_name="SpatialSeries",
        location="/",
        object_type="SpatialSeries",
    )


def test_pass_check_spatial_series_unit():
    for unit in ("meters", "centimeters", "millimeters", "micrometers", "degrees", "radians", "pixels", "n.a."):
        spatial_series = SpatialSeries(
            name="SpatialSeries",
            description="description",
            data=np.ones((10,)),
            rate=3.0,
            reference_frame="reference_frame",
            unit=unit,
        )
        assert check_spatial_series_unit(spatial_series) is None


def test_skip_check_spatial_series_unit_in_compass_direction():
    compass_direction = CompassDirection(
        spatial_series=SpatialSeries(
            name="SpatialSeries",
            description="description",
            data=np.ones((10,)),
            rate=3.0,
            reference_frame="reference_frame",
            unit="kilometers",
        )
    )
    spatial_series = compass_direction.spatial_series["SpatialSeries"]
    assert check_spatial_series_unit(spatial_series) is None


def test_fail_check_spatial_series_unit():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10,)),
        rate=3.0,
        reference_frame="reference_frame",
        unit="kilometers",
    )
    result = check_spatial_series_unit(spatial_series)
    assert result == InspectorMessage(
        message=(
            "SpatialSeries unit 'kilometers' is not a valid spatial unit. "
            "Valid units are: centimeters, degrees, meters, micrometers, millimeters, n.a., pixels, radians. "
            "If the unit is not known, use 'n.a.' (not available) as a placeholder."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_spatial_series_unit",
        object_type="SpatialSeries",
        object_name="SpatialSeries",
        location="/",
    )


def test_fail_check_spatial_series_unit_none():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=np.ones((10,)),
        rate=3.0,
        reference_frame="reference_frame",
    )
    spatial_series.fields["unit"] = None
    result = check_spatial_series_unit(spatial_series)
    assert result is not None


def test_check_spatial_series_dims_list_data():
    """PyNWB accepts a plain list for data; the check must not assume a .shape attribute."""
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=[[1.0, 2.0, 3.0, 4.0], [5.0, 6.0, 7.0, 8.0]],
        rate=3.0,
        reference_frame="reference_frame",
    )
    assert check_spatial_series_dims(spatial_series) == InspectorMessage(
        message="SpatialSeries should have 1 column (x), 2 columns (x, y), or 3 columns (x, y, z).",
        importance=Importance.CRITICAL,
        check_function_name="check_spatial_series_dims",
        object_type="SpatialSeries",
        object_name="SpatialSeries",
        location="/",
    )


def test_pass_check_spatial_series_dims_list_data():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=[[1.0, 2.0], [3.0, 4.0]],
        rate=3.0,
        reference_frame="reference_frame",
    )
    assert check_spatial_series_dims(spatial_series) is None


def test_check_spatial_series_radians_magnitude_list_data():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=[[1.0, 2.0], [3.0, 10.0]],
        unit="radians",
        rate=3.0,
        reference_frame="reference_frame",
    )
    assert check_spatial_series_radians_magnitude(spatial_series) == InspectorMessage(
        message="SpatialSeries with units of radians must have values between -2pi and 2pi.",
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_spatial_series_radians_magnitude",
        object_type="SpatialSeries",
        object_name="SpatialSeries",
        location="/",
    )


def test_pass_check_spatial_series_radians_magnitude_list_data():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=[[1.0, 2.0], [3.0, 4.0]],
        unit="radians",
        rate=3.0,
        reference_frame="reference_frame",
    )
    assert check_spatial_series_radians_magnitude(spatial_series) is None


def test_check_spatial_series_degrees_magnitude_list_data():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=[[1.0, 2.0], [3.0, 400.0]],
        unit="degrees",
        rate=3.0,
        reference_frame="reference_frame",
    )
    assert check_spatial_series_degrees_magnitude(spatial_series) == InspectorMessage(
        message="SpatialSeries with units of degrees must have values between -360 and 360.",
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_spatial_series_degrees_magnitude",
        object_type="SpatialSeries",
        object_name="SpatialSeries",
        location="/",
    )


def test_pass_check_spatial_series_degrees_magnitude_list_data():
    spatial_series = SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=[[1.0, 2.0], [3.0, 4.0]],
        unit="degrees",
        rate=3.0,
        reference_frame="reference_frame",
    )
    assert check_spatial_series_degrees_magnitude(spatial_series) is None


def _make_track(low: float, high: float, num_samples: int = 1000) -> np.ndarray:
    """Make an (x, y) track that moves back and forth between `low` and `high`."""
    phase = np.linspace(0, 10 * np.pi, num_samples)
    return low + (high - low) * (1 + np.column_stack([np.sin(phase), np.cos(phase)])) / 2


def _make_spatial_series(data, **kwargs) -> SpatialSeries:
    return SpatialSeries(
        name="SpatialSeries",
        description="description",
        data=data,
        rate=30.0,
        reference_frame="reference_frame",
        **kwargs,
    )


def test_check_spatial_series_meters_range():
    # The unit is left out on purpose, since PyNWB then uses "meters"
    spatial_series = _make_spatial_series(data=_make_track(low=100.0, high=900.0))
    assert check_spatial_series_meters_range(spatial_series) == InspectorMessage(
        message=(
            "SpatialSeries has unit 'meters' but its values cover 800 m. "
            "Check that the unit and conversion are correct."
        ),
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_spatial_series_meters_range",
        object_type="SpatialSeries",
        object_name="SpatialSeries",
        location="/",
    )


def test_check_spatial_series_meters_range_1d_list_data():
    spatial_series = _make_spatial_series(data=[float(value) for value in range(1000)], unit="meters")
    assert check_spatial_series_meters_range(spatial_series) is not None


def test_check_spatial_series_meters_range_applies_conversion():
    data = _make_track(low=0.0, high=1.0)
    assert check_spatial_series_meters_range(_make_spatial_series(data=data, conversion=1000.0)) is not None


def test_check_spatial_series_meters_range_animal_still_at_start():
    data = np.concatenate([np.full((300, 2), 300.0), _make_track(low=100.0, high=900.0)])
    assert check_spatial_series_meters_range(_make_spatial_series(data=data)) is not None


def test_pass_check_spatial_series_meters_range():
    assert check_spatial_series_meters_range(_make_spatial_series(data=_make_track(low=0.0, high=1.0))) is None


def test_pass_check_spatial_series_meters_range_conversion():
    data = _make_track(low=100.0, high=900.0)
    assert check_spatial_series_meters_range(_make_spatial_series(data=data, conversion=0.001)) is None


def test_pass_check_spatial_series_meters_range_large_offset():
    data = _make_track(low=0.0, high=50.0)
    assert check_spatial_series_meters_range(_make_spatial_series(data=data, offset=500_000.0)) is None


def test_pass_check_spatial_series_meters_range_single_glitch():
    data = _make_track(low=0.0, high=1.0)
    data[500] = 5000.0  # a sampled row
    assert check_spatial_series_meters_range(_make_spatial_series(data=data)) is None


def test_pass_check_spatial_series_meters_range_all_nan():
    assert check_spatial_series_meters_range(_make_spatial_series(data=np.full((1000, 2), np.nan))) is None


def test_pass_check_spatial_series_meters_range_other_unit():
    data = _make_track(low=100.0, high=900.0)
    assert check_spatial_series_meters_range(_make_spatial_series(data=data, unit="pixels")) is None


def test_pass_check_spatial_series_meters_range_inside_compass_direction():
    spatial_series = _make_spatial_series(data=_make_track(low=0.0, high=360.0), unit="meters")
    CompassDirection(spatial_series=spatial_series)
    assert check_spatial_series_meters_range(spatial_series) is None
