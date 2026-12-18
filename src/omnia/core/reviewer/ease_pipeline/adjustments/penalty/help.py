"""A penalty for help the answer was given: :class:`HelpPenalty`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.core.reviewer.ease_pipeline.adjustments.adjustment import Adjustment
from omnia.core.reviewer.ease_pipeline.adjustments.combiner import AdjustmentTotals


@dataclass(frozen=True)
class HelpPenalty(Adjustment):
    """The question helped the answer (a hint shown): the score pays ``value``.

    Counted into the penalty ``P``, so it lowers the score by a share of itself:
    ``s' = (1 − P)·s``.
    """

    def combine_into(self, totals: AdjustmentTotals) -> None:
        totals.add_penalty(self.label, self.value)
