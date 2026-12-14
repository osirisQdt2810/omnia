"""What the gate concludes.

- ``outcome``: :class:`Outcome`, one entry's verdict (or a fall-through).
- ``report``: :class:`GateReport`, the verdict as the PR comment and the job summary.
- ``precision``: :class:`PrecisionTally`, how each source's findings fared.
- ``gate``: :class:`GateVerdict`, the PR review's one verdict (description, gate, Claude).
"""
