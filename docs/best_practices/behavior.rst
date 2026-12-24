Behavior
========


SpatialSeries
-------------

:ref:`nwb-schema:sec-SpatialSeries` objects are specifically for the position (angular or translational) of a Subject over time. Related data such as velocity and acceleration should be placed in a different neurodata object.

.. _best_practice_spatial_series_dimensionality:

SpatialSeries Dimensionality
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:ref:`nwb-schema:sec-SpatialSeries` should have 1 column (x), 2 columns (x, y), or 3 columns (x, y, z).

Check function: :py:meth:`~nwbinspector.checks._behavior.check_spatial_series_dims`


.. _best_practice_spatial_series_units:

SpatialSeries Units
~~~~~~~~~~~~~~~~~~~

When a :ref:`nwb-schema:sec-SpatialSeries` is in a :ref:`nwb-schema:sec-CompassDirection`, the units should either be
"degrees" or "radians".

Check function: :py:meth:`~nwbinspector.checks._behavior.check_compass_direction_unit`


.. _best_practice_spatial_series_general_units:

SpatialSeries General Units
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A :ref:`nwb-schema:sec-SpatialSeries` that is not inside a :ref:`nwb-schema:sec-CompassDirection` should have a unit from
the following recognized set: "meters", "centimeters", "millimeters", "micrometers", "degrees", "radians", "pixels",
or "n.a." (not available) as a placeholder when the unit is not known.
These follow the PyNWB convention of full SI words in plural form.

Check function: :py:meth:`~nwbinspector.checks._behavior.check_spatial_series_unit`


.. _best_practice_spatial_series_values:

SpatialSeries Data Values
~~~~~~~~~~~~~~~~~~~~~~~~~

When a :ref:`nwb-schema:sec-SpatialSeries` has units "radians", it should have data values between -2π and 2π. When a
:ref:`nwb-schema:sec-SpatialSeries` has units "degrees", it should have data values between -360 and 360.

When a :ref:`nwb-schema:sec-SpatialSeries` has units "meters", its values after applying ``conversion`` and ``offset``
should cover a range that is plausible for the experiment. A range over 100 meters often means that the values are in
another unit, such as pixels, or are not positions, such as video frame numbers. Recordings that really cover such a
distance, such as outdoor tracking, can ignore this suggestion.

Check functions: :py:meth:`~nwbinspector.checks.behavior.check_spatial_series_radians_magnitude`,
:py:meth:`~nwbinspector.checks._behavior.check_spatial_series_degrees_magnitude`,
:py:meth:`~nwbinspector.checks._behavior.check_spatial_series_meters_range`
