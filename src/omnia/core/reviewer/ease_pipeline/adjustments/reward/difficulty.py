"""A reward for a harder question: :class:`DifficultyReward`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.core.reviewer.ease_pipeline.adjustments.adjustment import Adjustment
from omnia.core.reviewer.ease_pipeline.adjustments.combiner import AdjustmentTotals


@dataclass(frozen=True)
class DifficultyReward(Adjustment):
    """The question was harder than usual (a Level-2 round): the score earns ``value``.

    Counted into the reward ``R``, which fills that share of what the score lacks:
    ``s'' = s' + R·(1 − s')``. So a wrong answer still earns ``R``, and a near-perfect one
    gains little.
    """

    def combine_into(self, totals: AdjustmentTotals) -> None:
        totals.add_reward(self.label, self.value)
