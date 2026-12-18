"""One grader's adjustments, combined and applied to its score (:class:`AdjustmentCombiner`).

For one grader, over the adjustments declared for the showing that apply to its source:

* the penalties combine as independent deductions, ``P = 1 − Π(1 − pᵢ)`` (two 10 % cost 19 %,
  never more than everything), and the rewards likewise, ``R = 1 − Π(1 − rⱼ)``;
* the penalty is paid first, ``s' = (1 − P)·s``; the reward then fills part of what is left,
  ``s'' = s' + R·(1 − s')``. Together: ``s'' = R + (1 − R)(1 − P)·s``.

So no adjustment leaves the score as it was; the lowest score is ``R`` (a wrong answer at a
rewarded showing still earns it); only a perfect answer with no penalty reaches 100 %; and the
higher the score, the less the reward adds. The grader then reads ``s''`` through its own bands:
no band is moved and no button forced.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text, tr
from omnia.core.reviewer.ease_pipeline.adjustments.adjustment import Adjustment

#: How Grading Status groups the adjustments by kind: ``items`` is each one's label and value.
_PENALTIES = Text("penalty ({items})", "phạt ({items})")
_REWARDS = Text("reward ({items})", "thưởng ({items})")


def _clamped(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


class AdjustmentTotals:
    """The penalty ``P`` and the reward ``R`` one grader's adjustments add up to.

    Each total is kept as the product of what its parts leave (``Π(1 − v)``) and read back
    rounded far below anything a percent shows, so one declarer's 0.2 reads back as 0.2.
    """

    def __init__(self) -> None:
        self._kept_penalty = 1.0
        self._kept_reward = 1.0
        self._penalties: list[tuple[Any, float]] = []
        self._rewards: list[tuple[Any, float]] = []

    def add_penalty(self, label: Any, value: float) -> None:
        """Count a penalty of ``value`` (0..1) called ``label``."""
        self._kept_penalty *= 1.0 - _clamped(value)
        self._penalties.append((label, -_clamped(value)))

    def add_reward(self, label: Any, value: float) -> None:
        """Count a reward of ``value`` (0..1) called ``label``."""
        self._kept_reward *= 1.0 - _clamped(value)
        self._rewards.append((label, _clamped(value)))

    @property
    def penalty(self) -> float:
        """``P``, 0..1 (0: none)."""
        return _clamped(round(1.0 - self._kept_penalty, 12))

    @property
    def reward(self) -> float:
        """``R``, 0..1 (0: none)."""
        return _clamped(round(1.0 - self._kept_reward, 12))

    @property
    def steps(self) -> tuple[tuple[Any, float], ...]:
        """``(label, signed value)`` of each part, penalties (negative) before rewards."""
        return tuple(self._penalties + self._rewards)


@dataclass(frozen=True)
class AdjustedScore:
    """A grader's own score and what the showing's adjustments made of it.

    Attributes:
        raw: The score the grader measured, 0..1 (its own deductions already paid).
        penalty: ``P``, the penalties that applied, combined.
        reward: ``R``, the rewards that applied, combined.
        final: ``s'' = R + (1 − R)(1 − P)·raw``: the score the grader grades by.
        steps: ``(label, signed value)`` of each adjustment, penalties (negative) first, for
            Grading Status: ``(("cue hint", -0.05), ("Memory Stages Level 2", 0.5))``.
    """

    raw: float
    penalty: float
    reward: float
    final: float
    steps: tuple[tuple[Any, float], ...] = ()

    @classmethod
    def unchanged(cls, score: float) -> AdjustedScore:
        """``score`` with nothing adjusted (a grader asked outside the pipeline)."""
        return cls(_clamped(score), 0.0, 0.0, _clamped(score))

    def words(self) -> str:
        """The adjustments grouped by kind, in the interface language: ``"penalty (cue hint
        −10%, looked it up −20%) · reward (Memory Stages Level 2 +50%)"``. A kind with none is
        left out; ``""`` when nothing was adjusted."""
        penalties = [
            f"{tr(label)} −{self.percent(-value)}"
            for label, value in self.steps
            if value < 0
        ]
        rewards = [
            f"{tr(label)} +{self.percent(value)}"
            for label, value in self.steps
            if value > 0
        ]
        groups = [
            tr(kind.format(items=", ".join(items)))
            for kind, items in ((_PENALTIES, penalties), (_REWARDS, rewards))
            if items
        ]
        return " · ".join(groups)

    @staticmethod
    def percent(value: float) -> str:
        """``0.755`` -> ``"75.5%"``: one decimal at most, none when whole."""
        return f"{round(value * 100, 1):g}%"


class AdjustmentCombiner:
    """Combines the adjustments that apply to one grader and applies them to its score."""

    def totals(self, adjustments: Iterable[Adjustment]) -> AdjustmentTotals:
        """``P`` and ``R`` of ``adjustments``, each added to the total it belongs to."""
        totals = AdjustmentTotals()
        for adjustment in adjustments:
            adjustment.combine_into(totals)
        return totals

    def apply(self, score: float, totals: AdjustmentTotals) -> AdjustedScore:
        """``score`` with ``totals`` paid then earned: ``s'' = R + (1 − R)(1 − P)·s``."""
        raw = _clamped(score)
        penalty, reward = totals.penalty, totals.reward
        paid = (1.0 - penalty) * raw
        final = _clamped(paid + reward * (1.0 - paid))
        return AdjustedScore(raw, penalty, reward, final, totals.steps)

    def adjust(self, score: float, adjustments: Iterable[Adjustment]) -> AdjustedScore:
        """``score`` with ``adjustments`` combined and applied."""
        return self.apply(score, self.totals(adjustments))
