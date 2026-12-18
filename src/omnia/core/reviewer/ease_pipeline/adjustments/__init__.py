"""Penalties and rewards a feature declares for a showing, applied per grader (ADR-112).

A feature declares an :class:`Adjustment` for the showing on screen: a :class:`HelpPenalty`
(a hint) or a :class:`DifficultyReward` (a harder question), limited to the sources it applies
to. Each grader hands the pipeline the score it measured and gets back an
:class:`AdjustedScore` made only of the adjustments for its own source:
``s'' = R + (1 − R)(1 − P)·s``. It then grades ``s''`` by its own bands.

Modules:

- ``adjustment``: :class:`Adjustment`, the interface (value, sources, label, owner).
- ``combiner``: :class:`AdjustmentCombiner`, :class:`AdjustmentTotals` and
  :class:`AdjustedScore`, the formula.
- ``declarations``: :class:`AdjustmentDeclarations`, what is declared for each showing.
- ``penalty``: :class:`HelpPenalty`.
- ``reward``: :class:`DifficultyReward`.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.reviewer.ease_pipeline.adjustments.adjustment import Adjustment
from omnia.core.reviewer.ease_pipeline.adjustments.combiner import (
    AdjustedScore,
    AdjustmentCombiner,
    AdjustmentTotals,
)
from omnia.core.reviewer.ease_pipeline.adjustments.declarations import (
    AdjustmentDeclarations,
)
from omnia.core.reviewer.ease_pipeline.adjustments.penalty import HelpPenalty
from omnia.core.reviewer.ease_pipeline.adjustments.reward import DifficultyReward

__all__ = [
    "AdjustedScore",
    "Adjustment",
    "AdjustmentCombiner",
    "AdjustmentDeclarations",
    "AdjustmentTotals",
    "DifficultyReward",
    "HelpPenalty",
]
