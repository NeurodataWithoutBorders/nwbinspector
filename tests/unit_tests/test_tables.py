import json
import platform
import warnings
from unittest import TestCase

import numpy as np
from hdmf.common import DynamicTable, DynamicTableRegion, MeaningsTable, VectorData
from numpy.lib import NumpyVersion
from pynwb.file import Device, ElectrodeGroup, ElectrodesTable, TimeIntervals, Units

from nwbinspector import Importance, InspectorMessage
from nwbinspector.checks import (
    check_col_not_nan,
    check_column_binary_capability,
    check_dynamic_table_region_data_validity,
    check_empty_table,
    check_ids_unique,
    check_meanings_table_includes_all_values,
    check_meanings_table_values_unique,
    check_single_row,
    check_table_time_columns_are_not_negative,
    check_table_values_for_dict,
    check_time_interval_time_columns,
    check_time_intervals_duration,
    check_time_intervals_start_time_not_constant,
    check_time_intervals_stop_after_start,
    check_vector_index_data_validity,
)


class TestCheckDynamicTableRegion(TestCase):
    def setUp(self):
        self.table = DynamicTable(name="test_table", description="")
        self.table.add_column(name="test_column", description="")
        for _ in range(10):
            self.table.add_row(test_column=1)

    def test_check_dynamic_table_region_data_validity_lt_zero(self):
        # Build with valid indices, then assign out-of-range values to bypass HDMF's construction-time bounds check
        dynamic_table_region = DynamicTableRegion(name="dyn_tab", description="desc", data=[0, 1], table=self.table)
        dynamic_table_region.data[:] = [-1, 0]

        assert check_dynamic_table_region_data_validity(dynamic_table_region) == InspectorMessage(
            message="Some elements of dyn_tab are out of range because they are less than 0.",
            importance=Importance.CRITICAL,
            check_function_name="check_dynamic_table_region_data_validity",
            object_type="DynamicTableRegion",
            object_name="dyn_tab",
            location="/",
        )

    def test_check_dynamic_table_region_data_validity_gt_len(self):
        # Build with valid indices, then assign out-of-range values to bypass HDMF's construction-time bounds check
        dynamic_table_region = DynamicTableRegion(name="dyn_tab", description="desc", data=[0, 1], table=self.table)
        dynamic_table_region.data[:] = [0, 20]

        assert check_dynamic_table_region_data_validity(dynamic_table_region) == InspectorMessage(
            message=(
                "Some elements of dyn_tab are out of range because they are greater than or equal to the length of "
                "the target table. Note that data should contain indices, not ids."
            ),
            importance=Importance.CRITICAL,
            check_function_name="check_dynamic_table_region_data_validity",
            object_type="DynamicTableRegion",
            object_name="dyn_tab",
            location="/",
        )

    def test_check_dynamic_table_region_data_validity_eq_len(self):
        """An index equal to the table length is the first out-of-range value and must be flagged."""
        dynamic_table_region = DynamicTableRegion(name="dyn_tab", description="desc", data=[0, 1], table=self.table)
        dynamic_table_region.data[:] = [0, len(self.table)]

        assert check_dynamic_table_region_data_validity(dynamic_table_region) == InspectorMessage(
            message=(
                "Some elements of dyn_tab are out of range because they are greater than or equal to the length of "
                "the target table. Note that data should contain indices, not ids."
            ),
            importance=Importance.CRITICAL,
            check_function_name="check_dynamic_table_region_data_validity",
            object_type="DynamicTableRegion",
            object_name="dyn_tab",
            location="/",
        )

    def test_pass_check_dynamic_table_region_data_last_index(self):
        """The last valid index is len(table) - 1 and must not be flagged."""
        dynamic_table_region = DynamicTableRegion(
            name="dyn_tab", description="desc", data=[0, len(self.table) - 1], table=self.table
        )

        assert check_dynamic_table_region_data_validity(dynamic_table_region) is None

    def test_pass_check_dynamic_table_region_data(self):
        dynamic_table_region = DynamicTableRegion(name="dyn_tab", description="desc", data=[0, 1, 2], table=self.table)

        assert check_dynamic_table_region_data_validity(dynamic_table_region) is None


def test_check_empty_table_with_data():
    table = DynamicTable(name="test_table", description="")
    table.add_column(name="test_column", description="")
    table.add_row(test_column=1)

    assert check_empty_table(table=table) is None


def test_check_empty_table_without_data():
    assert check_empty_table(table=DynamicTable(name="test_table", description="")) == InspectorMessage(
        message="This table has no data added to it.",
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_empty_table",
        object_type="DynamicTable",
        object_name="test_table",
        location="/",
    )


def test_check_time_intervals_start_time_not_constant_fail_all_zero():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=0.0, stop_time=1.0)
    time_intervals.add_row(start_time=0.0, stop_time=2.0)

    assert check_time_intervals_start_time_not_constant(time_intervals) == InspectorMessage(
        message=(
            "All start_time values are the same value 0.0. "
            "start_times should be in non-decreasing order and should be "
            "with respect to the session start time."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_time_intervals_start_time_not_constant",
        object_type="TimeIntervals",
        object_name="test_table",
        location="/",
    )


def test_check_time_intervals_start_time_not_constant_fail_nonzero():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=5.0, stop_time=6.0)
    time_intervals.add_row(start_time=5.0, stop_time=7.0)

    assert check_time_intervals_start_time_not_constant(time_intervals) == InspectorMessage(
        message=(
            "All start_time values are the same value 5.0. "
            "start_times should be in non-decreasing order and should be "
            "with respect to the session start time."
        ),
        importance=Importance.CRITICAL,
        check_function_name="check_time_intervals_start_time_not_constant",
        object_type="TimeIntervals",
        object_name="test_table",
        location="/",
    )


def test_check_time_intervals_start_time_not_constant_pass():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=0.0, stop_time=1.0)
    time_intervals.add_row(start_time=1.0, stop_time=2.0)

    assert check_time_intervals_start_time_not_constant(time_intervals) is None


def test_check_time_intervals_start_time_not_constant_pass_empty():
    time_intervals = TimeIntervals(name="test_table", description="desc")

    assert check_time_intervals_start_time_not_constant(time_intervals) is None


def test_check_time_intervals_start_time_not_constant_pass_single_row():
    """A single row with start_time=0 is fine."""
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=0.0, stop_time=1.0)

    assert check_time_intervals_start_time_not_constant(time_intervals) is None


def test_check_time_interval_time_columns():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=2.0, stop_time=3.0)
    time_intervals.add_row(start_time=1.0, stop_time=2.0)

    assert check_time_interval_time_columns(time_intervals) == InspectorMessage(
        message=(
            "['start_time'] are time columns but the values are not in ascending order. "
            "All times should be in seconds with respect to the session start time."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_time_interval_time_columns",
        object_type="TimeIntervals",
        object_name="test_table",
        location="/",
    )


def test_pass_check_time_interval_time_columns():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=1.0, stop_time=2.0)
    time_intervals.add_row(start_time=2.0, stop_time=3.0)

    assert check_time_interval_time_columns(time_intervals) is None


def test_check_time_intervals_stop_after_start():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=2.0, stop_time=1.5)
    time_intervals.add_row(start_time=3.0, stop_time=1.5)

    assert check_time_intervals_stop_after_start(time_intervals) == InspectorMessage(
        message=(
            "stop_times should be greater than start_times. Make sure the stop times are with respect to the "
            "session start time. 2 rows have a stop_time at or before its start_time, first at row 0."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_time_intervals_stop_after_start",
        object_type="TimeIntervals",
        object_name="test_table",
        location="/",
    )


def test_check_time_intervals_stop_equal_start():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=2.0, stop_time=2.0)
    time_intervals.add_row(start_time=3.0, stop_time=3.5)

    assert check_time_intervals_stop_after_start(time_intervals) == InspectorMessage(
        message=(
            "stop_times should be greater than start_times. Make sure the stop times are with respect to the "
            "session start time. 1 row has a stop_time at or before its start_time, first at row 0."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_time_intervals_stop_after_start",
        object_type="TimeIntervals",
        object_name="test_table",
        location="/",
    )


def test_check_time_intervals_stop_after_start_after_first_200():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    for row in range(300):
        stop_time = row - 0.5 if row >= 250 else row + 0.5
        time_intervals.add_row(start_time=float(row), stop_time=stop_time)

    assert check_time_intervals_stop_after_start(time_intervals, nelems=200) is None
    assert check_time_intervals_stop_after_start(time_intervals).message.endswith(
        "50 rows have a stop_time at or before its start_time, first at row 250."
    )


def test_check_time_interval_time_columns_after_first_200():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    for row in range(300):
        start_time = float(row) if row != 250 else 0.0
        time_intervals.add_row(start_time=start_time, stop_time=start_time + 0.5)

    assert check_time_interval_time_columns(time_intervals, nelems=200) is None
    assert check_time_interval_time_columns(time_intervals) is not None


def test_pass_check_time_intervals_stop_after_start():
    time_intervals = TimeIntervals(name="test_table", description="desc")
    time_intervals.add_row(start_time=2.0, stop_time=2.5)
    time_intervals.add_row(start_time=3.0, stop_time=3.5)

    assert check_time_intervals_stop_after_start(time_intervals) is None


class TestCheckBinaryColumns(TestCase):
    def setUp(self):
        self.table = DynamicTable(name="test_table", description="")

    def test_non_binary_pass(self):
        self.table.add_column(name="test_col", description="")
        for x in [1.0, 2.0, 3.0]:
            self.table.add_row(test_col=x)

        assert check_column_binary_capability(table=self.table) is None

    def test_array_of_non_binary_pass(self):
        self.table.add_column(name="test_col", description="")
        for x in [[1.0, 2.0], [2.0, 3.0], [1.0, 2.0]]:
            self.table.add_row(test_col=x)

        assert check_column_binary_capability(table=self.table) is None

    def test_jagged_array_of_non_binary_pass(self):
        self.table.add_column(name="test_col", description="", index=True)
        for x in [[1.0, 2.0], [1.0, 2.0, 3.0], [1.0, 2.0]]:
            self.table.add_row(test_col=x)

        assert check_column_binary_capability(table=self.table) is None

    def test_no_saved_bytes_pass(self):
        self.table.add_column(name="test_col", description="")
        for x in np.array([1, 0, 1, 0], dtype="uint8"):
            self.table.add_row(test_col=x)

        assert check_column_binary_capability(table=self.table) is None

    def test_binary_floats_fail(self):
        self.table.add_column(name="test_col", description="")
        for x in [1.0, 0.0, 1.0, 0.0, 1.0]:
            self.table.add_row(test_col=x)

        assert check_column_binary_capability(table=self.table) == [
            InspectorMessage(
                message=(
                    "Column 'test_col' uses 'floats' but has binary values [0. 1.]. Consider making it boolean instead "
                    "and renaming the column to start with 'is_'; doing so will save 35.00B."
                ),
                importance=Importance.BEST_PRACTICE_SUGGESTION,
                check_function_name="check_column_binary_capability",
                object_type="DynamicTable",
                object_name="test_table",
                location="/",
            )
        ]

    def test_binary_int_fail(self):
        self.table.add_column(name="test_col", description="")
        for x in [1, 0, 1, 0, 1]:
            self.table.add_row(test_col=x)
        # the default numpy int in Windows with NumPy < 2 is int32. otherwise it is int64.
        if platform.system() == "Windows" and NumpyVersion(np.__version__) < "2.0.0":
            platform_saved_bytes = "15.00B"
        else:
            platform_saved_bytes = "35.00B"

        assert check_column_binary_capability(table=self.table) == [
            InspectorMessage(
                message=(
                    "Column 'test_col' uses 'integers' but has binary values [0 1]. Consider making it boolean "
                    f"instead and renaming the column to start with 'is_'; doing so will save {platform_saved_bytes}."
                ),
                importance=Importance.BEST_PRACTICE_SUGGESTION,
                check_function_name="check_column_binary_capability",
                object_type="DynamicTable",
                object_name="test_table",
                location="/",
            )
        ]

    def test_binary_string_fail(self):
        self.table.add_column(name="test_col", description="")
        for x in ["YES", "NO", "NO", "YES"]:
            self.table.add_row(test_col=x)
        assert check_column_binary_capability(table=self.table) == [
            InspectorMessage(
                message=(
                    "Column 'test_col' uses 'strings' but has binary values ['NO' 'YES']. Consider making it boolean "
                    "instead and renaming the column to start with 'is_'; doing so will save 44.00B."
                ),
                importance=Importance.BEST_PRACTICE_SUGGESTION,
                check_function_name="check_column_binary_capability",
                object_type="DynamicTable",
                object_name="test_table",
                location="/",
            )
        ]

    def test_binary_string_pass(self):
        self.table.add_column(name="test_col", description="")
        for x in ["testing", "testingAgain", "MoreTesting", "testing"]:
            self.table.add_row(test_col=x)
        assert check_column_binary_capability(table=self.table) is None


def test_check_binary_skip_pre_defined_columns():
    units = Units()
    units.add_unit(spike_times=[0], waveform_mean=[0])
    units.add_unit(spike_times=[1], waveform_mean=[1])

    assert check_column_binary_capability(table=units) is None


def test_check_single_row_pass():
    table = DynamicTable(name="test_table", description="")
    table.add_column(name="test_column", description="")
    table.add_row(test_column=1)
    table.add_row(test_column=2)

    assert check_single_row(table=table) is None


def test_check_single_row_ignore_units():
    table = Units(
        name="Units",
    )  # default name when building through nwbfile
    table.add_unit(spike_times=[1, 2, 3])

    assert check_single_row(table=table) is None


def test_check_single_row_ignore_electrodes():
    table = ElectrodesTable()
    table.add_row(
        location="unknown",
        group=ElectrodeGroup(name="test_group", description="", device=Device(name="test_device"), location="unknown"),
        group_name="test_group",
    )

    assert check_single_row(table=table) is None


def test_check_single_row_fail():
    table = DynamicTable(name="test_table", description="")
    table.add_column(name="test_column", description="")
    table.add_row(test_column=1)

    assert check_single_row(table=table) == InspectorMessage(
        message="This table has only a single row; it may be better represented by another data type.",
        importance=Importance.BEST_PRACTICE_SUGGESTION,
        check_function_name="check_single_row",
        object_type="DynamicTable",
        object_name="test_table",
        location="/",
    )


def test_check_table_values_for_dict_non_str():
    table = DynamicTable(name="test_table", description="")
    table.add_column(name="test_column", description="")
    table.add_row(test_column=123)

    assert check_table_values_for_dict(table=table) is None


def test_check_table_values_for_dict_pass():
    table = DynamicTable(name="test_table", description="")
    table.add_column(name="test_column", description="")
    table.add_row(test_column="123")

    assert check_table_values_for_dict(table=table) is None


def test_check_table_values_for_dict_fail():
    table = DynamicTable(name="test_table", description="")
    table.add_column(name="test_column", description="")
    table.add_row(test_column=str(dict(a=1)))

    assert check_table_values_for_dict(table=table)[0] == InspectorMessage(
        message=(
            "The column 'test_column' contains a string value that contains a dictionary! Please unpack "
            "dictionaries as additional rows or columns of the table."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_table_values_for_dict",
        object_type="DynamicTable",
        object_name="test_table",
        location="/",
    )


def test_check_table_values_for_dict_json_case_fail():
    table = DynamicTable(name="test_table", description="")
    table.add_column(name="test_column", description="")
    table.add_row(test_column=json.dumps(dict(a=1)))

    assert check_table_values_for_dict(table=table) == [
        InspectorMessage(
            message=(
                "The column 'test_column' contains a string value that contains a dictionary! Please unpack "
                "dictionaries as additional rows or columns of the table. This string is also JSON loadable, so call "
                "`json.loads(...)` on the string to unpack."
            ),
            importance=Importance.BEST_PRACTICE_VIOLATION,
            check_function_name="check_table_values_for_dict",
            object_type="DynamicTable",
            object_name="test_table",
            location="/",
        )
    ]


def test_check_col_not_nan_pass():
    table = DynamicTable(name="test_table", description="")
    for name in ["test_column_not_nan", "test_column_string"]:
        table.add_column(name=name, description="")
    table.add_row(test_column_not_nan=1.0, test_column_string="abc")

    assert check_col_not_nan(table=table) is None


def test_check_col_not_nan_fail():
    """Addition of test_integer_type included from issue 241."""
    table = DynamicTable(name="test_table", description="")
    for name in ["test_column_not_nan_1", "test_column_nan_1", "test_integer_type", "test_column_nan_2"]:
        table.add_column(name=name, description="")
    for _ in range(400):
        table.add_row(
            test_column_not_nan_1=1.0, test_column_nan_1=np.nan, test_integer_type=1, test_column_nan_2=np.nan
        )

    assert check_col_not_nan(table=table) == [
        InspectorMessage(
            message="Column 'test_column_nan_1' might have all NaN values. Consider removing it from the table.",
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_col_not_nan",
            object_type="DynamicTable",
            object_name="test_table",
            location="/",
            file_path=None,
        ),
        InspectorMessage(
            message="Column 'test_column_nan_2' might have all NaN values. Consider removing it from the table.",
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_col_not_nan",
            object_type="DynamicTable",
            object_name="test_table",
            location="/",
            file_path=None,
        ),
    ]


def test_check_col_not_nan_fail_span_all_data():
    """Addition of test_integer_type included from issue 241."""
    table = DynamicTable(name="test_table", description="")
    for name in ["test_column_not_nan_1", "test_column_nan_1", "test_integer_type", "test_column_nan_2"]:
        table.add_column(name=name, description="")
    for _ in range(180):
        table.add_row(
            test_column_not_nan_1=1.0, test_column_nan_1=np.nan, test_integer_type=1, test_column_nan_2=np.nan
        )

    assert check_col_not_nan(table=table) == [
        InspectorMessage(
            message="Column 'test_column_nan_1' has all NaN values. Consider removing it from the table.",
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_col_not_nan",
            object_type="DynamicTable",
            object_name="test_table",
            location="/",
            file_path=None,
        ),
        InspectorMessage(
            message="Column 'test_column_nan_2' has all NaN values. Consider removing it from the table.",
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_col_not_nan",
            object_type="DynamicTable",
            object_name="test_table",
            location="/",
            file_path=None,
        ),
    ]


def test_fail_check_ids_unique():
    dt = DynamicTable(name="test_table", description="test", id=[0, 0, 1, 1])

    assert check_ids_unique(dt) == InspectorMessage(
        message="This table has ids that are not unique.",
        importance=Importance.CRITICAL,
        check_function_name="check_ids_unique",
        object_type="DynamicTable",
        object_name="test_table",
        location="/",
        file_path=None,
    )


def test_pass_check_ids_unique():
    dt = DynamicTable(name="test_table", description="test", id=[0, 1])

    assert check_ids_unique(dt) is None


def test_table_time_columns_are_not_negative_fail():
    test_table = DynamicTable(name="test_table", description="test")
    test_table.add_column(name="test_time", description="")
    test_table.add_column(name="start_time", description="")
    test_table.add_column(name="stop_time", description="")
    test_table.add_row(test_time=-2.0, start_time=-1.0, stop_time=3.0)

    assert check_table_time_columns_are_not_negative(test_table) == [
        InspectorMessage(
            message="Timestamps in column test_time should not be negative."
            " It is recommended to align the `session_start_time` or `timestamps_reference_time` to be the earliest time value that occurs in the data, and shift all other signals accordingly.",
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_table_time_columns_are_not_negative",
            object_type="DynamicTable",
            object_name="test_table",
            location="/",
        ),
        InspectorMessage(
            message="Timestamps in column start_time should not be negative."
            " It is recommended to align the `session_start_time` or `timestamps_reference_time` to be the earliest time value that occurs in the data, and shift all other signals accordingly.",
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_table_time_columns_are_not_negative",
            object_type="DynamicTable",
            object_name="test_table",
            location="/",
        ),
    ]


def test_table_time_columns_are_not_negative_pass():
    test_table = DynamicTable(name="test_table", description="test")
    test_table.add_column(name="test_time", description="")
    test_table.add_row(test_time=1.0)

    assert check_table_time_columns_are_not_negative(test_table) is None


def test_table_time_columns_are_not_negative_multidimensional_fail():
    """Test that the function handles multidimensional time data with negative values."""
    test_table = DynamicTable(name="test_table", description="test")
    test_table.add_column(name="test_time", description="")
    test_table.add_row(test_time=[-1.0, -1.0, -1.0, -1.0])
    test_table.add_row(test_time=[-1.0, -1.0, -1.0, -1.0])

    assert check_table_time_columns_are_not_negative(test_table) == [
        InspectorMessage(
            message="Timestamps in column test_time should not be negative."
            " It is recommended to align the `session_start_time` or `timestamps_reference_time` to be the earliest time value that occurs in the data, and shift all other signals accordingly.",
            importance=Importance.BEST_PRACTICE_SUGGESTION,
            check_function_name="check_table_time_columns_are_not_negative",
            object_type="DynamicTable",
            object_name="test_table",
            location="/",
        )
    ]


def test_table_time_columns_are_not_negative_multidimensional_pass():
    """Test that the function handles multidimensional time data with positive values."""
    test_table = DynamicTable(name="test_table", description="test")
    test_table.add_column(name="test_time", description="")
    test_table.add_row(test_time=[0.0, 1.0, 2.0, 3.0])
    test_table.add_row(test_time=[0.0, 1.0, 2.0, 3.0])

    assert check_table_time_columns_are_not_negative(test_table) is None


def test_check_time_intervals_duration_pass_short():
    """Test that short duration tables pass the check."""
    table = TimeIntervals(name="trials", description="test trials")
    table.add_row(start_time=0.0, stop_time=10.0)
    table.add_row(start_time=15.0, stop_time=25.0)
    table.add_row(start_time=30.0, stop_time=100.0)

    assert check_time_intervals_duration(table) is None


def test_check_time_intervals_duration_fail_exceeds_threshold():
    """Test that tables with duration exceeding 1 year fail."""
    one_year = 31557600.0
    table = TimeIntervals(name="trials", description="test trials")
    table.add_row(start_time=0.0, stop_time=100.0)
    table.add_row(start_time=one_year + 1000, stop_time=one_year + 2000)

    result = check_time_intervals_duration(table)
    assert result is not None
    assert "trials" in result.message
    assert "exceeds the threshold" in result.message
    assert result.importance == Importance.CRITICAL


def test_check_time_intervals_duration_pass_empty():
    """Test that empty tables pass."""
    table = TimeIntervals(name="trials", description="test trials")
    assert check_time_intervals_duration(table) is None


def test_check_time_intervals_duration_pass_custom_threshold():
    """Test that custom threshold works correctly."""
    table = TimeIntervals(name="trials", description="test trials")
    table.add_row(start_time=0.0, stop_time=100.0)
    table.add_row(start_time=150.0, stop_time=200.0)

    # Should fail with 100 second threshold
    result = check_time_intervals_duration(table, duration_threshold=100.0)
    assert result is not None

    # Should pass with 300 second threshold
    result = check_time_intervals_duration(table, duration_threshold=300.0)
    assert result is None


def test_check_time_intervals_duration_with_additional_time_columns():
    """Test that the check considers additional time columns ending in '_time'."""
    one_year = 31557600.0
    table = TimeIntervals(name="trials", description="test trials")
    table.add_column(name="custom_time", description="custom time column")
    table.add_row(start_time=0.0, stop_time=100.0, custom_time=0.0)
    table.add_row(start_time=150.0, stop_time=200.0, custom_time=one_year + 1000)

    result = check_time_intervals_duration(table)
    assert result is not None
    assert "trials" in result.message
    assert "exceeds the threshold" in result.message


def test_check_time_intervals_duration_pass_without_additional_time_columns():
    """Test that check passes additional time columns that are within the threshold."""
    table = TimeIntervals(name="trials", description="test trials")
    table.add_column(name="custom_time", description="custom time column")
    table.add_row(start_time=0.0, stop_time=10.0, custom_time=5.0)
    table.add_row(start_time=15.0, stop_time=25.0, custom_time=20.0)

    assert check_time_intervals_duration(table) is None


def _make_meanings_table(column_values: list, mapped_values: list) -> MeaningsTable:
    target = VectorData(name="response", description="Response codes.", data=column_values)
    meanings_table = MeaningsTable(target=target, description="Meanings of response codes.")
    for value in mapped_values:
        meanings_table.add_row(value=value, meaning=f"The meaning of {value}.")

    return meanings_table


def _make_meanings_table_with_repeated_values(column_values: list, mapped_values: list) -> MeaningsTable:
    """
    Make a MeaningsTable that maps some values more than once, as it can be read from a file.

    Since HDMF 6.3, creating such a table raises an error, while reading one from a file only warns. So the table is
    created in construct mode, the way HDMF creates it when reading a file.
    """
    target = VectorData(name="response", description="Response codes.", data=column_values)
    columns = [
        VectorData(name="value", description="The values.", data=list(mapped_values)),
        VectorData(
            name="meaning", description="The meanings.", data=[f"The meaning of {value}." for value in mapped_values]
        ),
    ]
    meanings_table = MeaningsTable.__new__(MeaningsTable, in_construct_mode=True)
    with warnings.catch_warnings():
        warnings.filterwarnings(action="ignore", message=".*more than one row for the same value.*")
        meanings_table.__init__(target=target, description="Meanings of response codes.", columns=columns)

    return meanings_table


def test_check_meanings_table_includes_all_values_pass():
    meanings_table = _make_meanings_table(column_values=["go", "stop", "go"], mapped_values=["go", "stop"])

    assert check_meanings_table_includes_all_values(meanings_table=meanings_table) is None


def test_check_meanings_table_includes_all_values_extra_entries_are_allowed():
    """The reverse direction is not an error: entries for values that never occur in the column."""
    meanings_table = _make_meanings_table(column_values=["go", "go"], mapped_values=["go", "stop", "pause"])

    assert check_meanings_table_includes_all_values(meanings_table=meanings_table) is None


def test_check_meanings_table_includes_all_values_missing_data_needs_no_entry():
    meanings_table = _make_meanings_table(column_values=["go", "n/a", "", None, float("nan")], mapped_values=["go"])

    assert check_meanings_table_includes_all_values(meanings_table=meanings_table) is None


def test_check_meanings_table_includes_all_values_fail():
    meanings_table = _make_meanings_table(column_values=["go", "stop", "pause"], mapped_values=["go"])

    assert check_meanings_table_includes_all_values(meanings_table=meanings_table) == InspectorMessage(
        message=(
            "Column 'response' contains values that have no entry in its MeaningsTable "
            "'response_meanings': 'stop', 'pause'. Every value of the annotated column should have "
            "an entry in the 'value' column of the MeaningsTable describing its meaning."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_meanings_table_includes_all_values",
        object_type="MeaningsTable",
        object_name="response_meanings",
        location="/",
    )


def test_check_meanings_table_includes_all_values_lists_only_a_few_values():
    column_values = [f"code_{index}" for index in range(8)]
    meanings_table = _make_meanings_table(column_values=column_values, mapped_values=["code_0"])

    message = check_meanings_table_includes_all_values(meanings_table=meanings_table).message
    assert "'code_1'" in message
    assert "'code_5'" in message
    assert "'code_6'" not in message
    assert "(and 2 more)" in message


def _make_empty_table_with_columns() -> DynamicTable:
    """A table with declared columns but no rows, which is valid NWB and should only trigger check_empty_table."""
    table = DynamicTable(name="test_table", description="")
    table.add_column(name="float_column", description="", data=np.array([], dtype=float))
    table.add_column(name="string_column", description="", data=np.array([], dtype=str))
    table.add_column(name="start_time", description="", data=np.array([], dtype=float))
    return table


def test_check_column_binary_capability_pass_empty_table():
    assert list(check_column_binary_capability(table=_make_empty_table_with_columns()) or []) == []


def test_check_table_values_for_dict_pass_empty_table():
    assert list(check_table_values_for_dict(table=_make_empty_table_with_columns()) or []) == []


def test_check_col_not_nan_pass_empty_table():
    assert list(check_col_not_nan(table=_make_empty_table_with_columns()) or []) == []


def test_check_table_time_columns_are_not_negative_pass_empty_table():
    assert list(check_table_time_columns_are_not_negative(table=_make_empty_table_with_columns()) or []) == []


def test_empty_table_with_columns_on_disk_produces_no_errors(tmp_path):
    """Regression test: a written zero-row table used to raise IndexError inside four table checks."""
    from pynwb import NWBHDF5IO

    from nwbinspector import inspect_nwbfile_object
    from nwbinspector.testing import make_minimal_nwbfile

    nwbfile = make_minimal_nwbfile()
    trials = TimeIntervals(name="trials", description="")
    trials.add_column(name="float_column", description="", data=np.array([], dtype=float))
    nwbfile.trials = trials

    nwbfile_path = tmp_path / "empty_trials.nwb"
    with NWBHDF5IO(path=nwbfile_path, mode="w") as io:
        io.write(nwbfile)

    # Pass the checks explicitly: other test modules register deliberately broken check functions into the global
    # registry, and those would show up as ERROR messages if the default check list were used
    checks = [
        check_empty_table,
        check_column_binary_capability,
        check_table_values_for_dict,
        check_col_not_nan,
        check_table_time_columns_are_not_negative,
    ]
    with NWBHDF5IO(path=nwbfile_path, mode="r") as io:
        messages = list(inspect_nwbfile_object(nwbfile_object=io.read(), checks=checks))

    error_messages = [message for message in messages if message.importance is Importance.ERROR]
    assert error_messages == []
    assert any(message.check_function_name == "check_empty_table" for message in messages)


def test_check_meanings_table_includes_all_values_compares_bytes_as_text():
    """Text read from a file can be bytes; it should match entries written as str."""
    meanings_table = _make_meanings_table(column_values=[b"go", b"stop"], mapped_values=["go", b"stop"])

    assert check_meanings_table_includes_all_values(meanings_table=meanings_table) is None


def test_check_meanings_table_includes_all_values_compares_numpy_values_as_python_values():
    meanings_table = _make_meanings_table(column_values=np.array([1.0, 2.0, 1.0]), mapped_values=[1.0, 2.0])

    assert check_meanings_table_includes_all_values(meanings_table=meanings_table) is None


def test_check_meanings_table_includes_all_values_compares_types():
    """An integer column does not match entries written as strings, as a dict lookup would not find them."""
    meanings_table = _make_meanings_table(column_values=[1, 2, 1], mapped_values=["1", "2"])

    message = check_meanings_table_includes_all_values(meanings_table=meanings_table).message
    assert "'response_meanings': 1, 2." in message


def test_check_meanings_table_values_unique_pass():
    meanings_table = _make_meanings_table(column_values=["go", "stop", "go"], mapped_values=["go", "stop"])

    assert check_meanings_table_values_unique(meanings_table=meanings_table) is None


def test_check_meanings_table_values_unique_fail():
    meanings_table = _make_meanings_table_with_repeated_values(
        column_values=["go", "stop"], mapped_values=["go", "stop", "go", "pause", "stop", "go"]
    )

    assert check_meanings_table_values_unique(meanings_table=meanings_table) == InspectorMessage(
        message=(
            "MeaningsTable 'response_meanings' repeats values in its 'value' column: 'go' (3 entries), "
            "'stop' (2 entries). Each value should have exactly one entry, so that its meaning is unambiguous."
        ),
        importance=Importance.BEST_PRACTICE_VIOLATION,
        check_function_name="check_meanings_table_values_unique",
        object_type="MeaningsTable",
        object_name="response_meanings",
        location="/",
    )


def test_check_meanings_table_values_unique_lists_only_a_few_values():
    mapped_values = [f"code_{index}" for index in range(8)] * 2
    meanings_table = _make_meanings_table_with_repeated_values(column_values=["code_0"], mapped_values=mapped_values)

    message = check_meanings_table_values_unique(meanings_table=meanings_table).message
    assert "'code_4' (2 entries)" in message
    assert "'code_5'" not in message
    assert "(and 3 more)" in message


def test_check_meanings_table_values_unique_compares_types():
    """Text read from a file can be bytes and matches str, but the integer 1 and the string "1" are distinct."""
    meanings_table = _make_meanings_table_with_repeated_values(column_values=[1], mapped_values=[1, "1", "go", b"go"])

    message = check_meanings_table_values_unique(meanings_table=meanings_table).message
    assert "'go' (2 entries)" in message
    assert "'1'" not in message


class TestCheckVectorIndexDataValidity(TestCase):
    def _write_units_and_rewrite_index(self, tmp_path, spike_times_per_unit, new_index):
        from datetime import datetime
        from uuid import uuid4

        import h5py
        from pynwb import NWBHDF5IO, NWBFile

        nwbfile_path = tmp_path / "units.nwb"
        nwbfile = NWBFile(
            session_description="", identifier=str(uuid4()), session_start_time=datetime.now().astimezone()
        )
        for spike_times in spike_times_per_unit:
            nwbfile.add_unit(spike_times=spike_times)
        with NWBHDF5IO(path=nwbfile_path, mode="w") as io:
            io.write(nwbfile)
        with h5py.File(name=nwbfile_path, mode="r+") as file:
            index_dataset = file["units/spike_times_index"]
            attributes = dict(index_dataset.attrs)
            del file["units/spike_times_index"]
            new_dataset = file.create_dataset(name="units/spike_times_index", data=np.asarray(new_index))
            for key, value in attributes.items():
                new_dataset.attrs[key] = value
        return nwbfile_path

    def test_valid(self):
        units = Units()
        units.add_unit(spike_times=[0.1, 0.2])
        units.add_unit(spike_times=[0.3])
        assert check_vector_index_data_validity(units["spike_times"]) is None

    def test_start_offsets_instead_of_end_offsets(self):
        import tempfile
        from pathlib import Path

        from pynwb import NWBHDF5IO

        with tempfile.TemporaryDirectory() as tmp_dir:
            nwbfile_path = self._write_units_and_rewrite_index(
                tmp_path=Path(tmp_dir),
                spike_times_per_unit=[[0.1, 0.2], [0.3, 0.4, 0.5], [0.6]],
                new_index=np.array([0, 2, 5], dtype=np.uint8),
            )
            with NWBHDF5IO(path=nwbfile_path, mode="r") as io:
                units = io.read().units
                result = check_vector_index_data_validity(units["spike_times"])
                assert result.importance == Importance.CRITICAL
                assert result.message == (
                    "The index 'spike_times_index' is not a valid set of end offsets into 'spike_times': its last "
                    "value is 5 but 'spike_times' has 6 elements, so the last 1 elements belong to no row. The values "
                    "of an index must be non-decreasing and end at the length of the data it indexes, otherwise rows "
                    "are given the wrong elements. The first value is 0, so the index may hold the start offset of "
                    "each row instead of the end offset, which gives every row the elements of the row before it."
                )

    def test_decreasing(self):
        import tempfile
        from pathlib import Path

        from pynwb import NWBHDF5IO

        with tempfile.TemporaryDirectory() as tmp_dir:
            nwbfile_path = self._write_units_and_rewrite_index(
                tmp_path=Path(tmp_dir),
                spike_times_per_unit=[[0.1, 0.2], [0.3, 0.4, 0.5], [0.6]],
                new_index=np.array([5, 2, 6], dtype=np.int64),
            )
            with NWBHDF5IO(path=nwbfile_path, mode="r") as io:
                units = io.read().units
                result = check_vector_index_data_validity(units["spike_times"])
                assert "its values decrease 1 time, first at row 1 (from 5 to 2)" in result.message
