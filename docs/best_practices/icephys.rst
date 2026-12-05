Intracellular electrophysiology
================================



IntracellularElectrode
----------------------


.. _best_practice_icephys_location:

Location
~~~~~~~~

The ``location`` field of an ``IntracellularElectrode`` should reflect your best estimate of the recorded brain area.
For mouse subjects, we recommend using terms from the :allen-brain-map:`Allen Brain Atlas <atlas>`, either the full
name or the abbreviation (e.g., ``Primary visual area`` or ``VISp``).

Check function: :py:meth:`~nwbinspector.checks._icephys.check_intracellular_electrode_location_allen_ccf`


.. _best_practice_intracellular_electrode_cell_id:

Intracellular electrode cell identifiers
-----------------------------------------

When the NWB schema provides a ``cell_id`` field, give each recorded cell a unique
identifier and reuse that identifier across recordings of the same cell.
This gives readers a way to associate recordings with the correct cell, even
when several cells are recorded in one session.

Check function: :py:meth:`~nwbinspector.checks._icephys.check_intracellular_electrode_cell_id_exists`
