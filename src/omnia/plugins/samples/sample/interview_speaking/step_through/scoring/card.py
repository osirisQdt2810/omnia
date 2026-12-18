"""The card's score from its parts', and the grade it reads as: :class:`CardScore`.

``score = Σ wₖ·sₖ / Σ wₖ`` over the parts that count, ``wₖ`` being part k's words: a long part
weighs more than a short one. A part skipped counts 0; a part answered to oneself is left out;
with none that counts, the card has no score and the learner's press stands. The ease pipeline
then applies the showing's penalties and rewards, and :meth:`CardScore.ease_for` reads the
result by the bands (:data:`BANDS`, Voice Answer's defaults).

Its words are what Grading Status and the card show: ``① 100% · ② 80% · ③ 0% · ④ 90% → 64% ·
Hard``.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GraderStatus
from omnia.plugins.samples.sample.interview_speaking.step_through.scoring.part import (
    PartScore,
)

#: The score bands, low to high: from each cutoff its grade (below the first, Again).
BANDS = ((0.5, 2), (0.8, 3), (0.95, 4))
_AGAIN = 1


def badge(index: int) -> str:
    """Part ``index`` (from 0) as a circled number: ①…⑳, then ``(21)``."""
    return chr(0x2460 + index) if 0 <= index < 20 else f"({index + 1})"


@dataclass(frozen=True)
class CardScore:
    """The parts' scores and weights, and what they make together.

    Attributes:
        parts: One score per part answered so far, in order.
        weights: Every part's weight (its words), in order.
    """

    parts: tuple[PartScore, ...]
    weights: tuple[int, ...]

    @property
    def score(self) -> Optional[float]:
        """The weighted score of the parts that count, 0..1; None when none counts."""
        counted = [
            (self._weight(p.index), p.score) for p in self.parts if p.score is not None
        ]
        total = sum(weight for weight, _score in counted)
        if not counted or total <= 0:
            return None
        return sum(weight * score for weight, score in counted) / total

    @staticmethod
    def ease_for(score: float) -> int:
        """The grade ``score`` reads as (each cutoff inclusive)."""
        ease = _AGAIN
        for cutoff, grade in BANDS:
            if GraderStatus.reaches(score, cutoff):
                ease = grade
        return ease

    @staticmethod
    def bands() -> str:
        """The bands in words, for Grading Status' tip."""
        return GraderStatus.band_words(
            EASE_NAMES[_AGAIN], [(cutoff, EASE_NAMES[grade]) for cutoff, grade in BANDS]
        )

    def line(self) -> str:
        """The parts so far: ``① 100% · ② 80% · ③ –``."""
        return " · ".join(f"{badge(p.index)} {p.percent}" for p in self.parts)

    def words(self, final: Optional[float] = None, ease: Optional[int] = None) -> str:
        """The parts, then the final score and its grade when given:
        ``① 100% · ② 80% → 64% · Hard``."""
        line = self.line()
        if final is None:
            return line
        grade = f" · {EASE_NAMES.get(ease, '')}" if ease else ""
        return f"{line} → {round(final * 100)}%{grade}"

    def _weight(self, index: int) -> int:
        return self.weights[index] if 0 <= index < len(self.weights) else 1

    @classmethod
    def of(cls, parts: Sequence[PartScore], weights: Sequence[int]) -> CardScore:
        """The card score of ``parts`` (any order) with ``weights``."""
        return cls(tuple(sorted(parts, key=lambda p: p.index)), tuple(weights))
