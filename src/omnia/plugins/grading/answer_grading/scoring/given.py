"""One given answer graded for a feature that asks its card in steps: :class:`GivenAnswerMarks`.

The core seam's provider (:class:`~omnia.core.reviewer.ease_pipeline.AnswerMarks`), published
while Answer Grading is on. Each answer falls into the same bands, with the same adjustments, as
the card's one answer would, and is logged once in the same statistics; it is only handed back,
never staged on the card.

A typed answer is measured here rather than read off Anki's comparison, which only exists on an
answer side: the characters both share, over all of both, as the answer script counts them (a
right one is on both lines of the comparison). Spaces, hyphens and apostrophes only join or split
words, so they do not count.

Pure: no ``aqt``/``anki`` import; the card's settings, the adjustments and the logs are handed in.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any, Optional

from omnia.core.reviewer.answer_events import CHOICE, AnswerEvent
from omnia.core.reviewer.ease_pipeline import (
    AdjustedScore,
    AnswerMarks,
    GradeSource,
    MeasuredEase,
)
from omnia.plugins.grading.answer_grading.scoring.choice import ChoiceBands
from omnia.plugins.grading.answer_grading.scoring.comparison import (
    GradingBands,
    accuracy_ratio,
    result_code,
)

#: What joins or splits words (the answer script's ``JOINERS``).
_JOINERS = re.compile(r"[\s\-‐-―'’]")


@dataclass(frozen=True)
class TypedMeasure:
    """How ``typed`` compares with one accepted answer.

    Attributes:
        good: Characters both share, counted on both sides.
        bad: Typed characters the answer does not have.
        missed: The answer's characters that were not typed.
    """

    good: int
    bad: int
    missed: int

    @property
    def ratio(self) -> float:
        """The share right, 0..1."""
        return accuracy_ratio(self.good, self.bad, self.missed)

    @classmethod
    def of(
        cls, expected: str, typed: str, *, case_sensitive: bool, loose: bool
    ) -> TypedMeasure:
        """``typed`` against ``expected``; ``loose``: punctuation does not count."""
        key = cls._letters(expected, case_sensitive, loose)
        said = cls._letters(typed, case_sensitive, loose)
        blocks = SequenceMatcher(None, key, said, autojunk=False).get_matching_blocks()
        shared = sum(block.size for block in blocks)
        return cls(2 * shared, len(said) - shared, len(key) - shared)

    @classmethod
    def closest(
        cls, expected: Sequence[str], typed: str, *, case_sensitive: bool, loose: bool
    ) -> TypedMeasure:
        """The best of ``typed`` against each answer that counts."""
        measures = (
            cls.of(answer, typed, case_sensitive=case_sensitive, loose=loose)
            for answer in expected
        )
        return max(measures, key=lambda measure: measure.ratio)

    @staticmethod
    def _letters(text: str, case_sensitive: bool, loose: bool) -> str:
        letters = _JOINERS.sub("", unicodedata.normalize("NFC", text))
        if loose:
            letters = "".join(c for c in letters if c.isalnum())
        return letters if case_sensitive else letters.casefold()


class GivenAnswerMarks(AnswerMarks):
    """Grades one typed or picked answer by the bands its card reads.

    Args:
        settings: The settings ``card`` reads; None where the feature is switched off.
        adjust: ``(card, source, score)``: the score with the showing's penalties and rewards.
        log_typed: ``(card, result code)``: keeps one typed answer for the statistics.
        log_choice: ``(card, event)``: keeps one pick.
    """

    def __init__(
        self,
        settings: Callable[[Any], Optional[Any]],
        adjust: Callable[[Any, GradeSource, float], AdjustedScore],
        log_typed: Callable[[Any, int], None],
        log_choice: Callable[[Any, AnswerEvent], None],
    ) -> None:
        self._settings = settings
        self._adjust = adjust
        self._log_typed = log_typed
        self._log_choice = log_choice

    def typed(
        self, card: Any, expected: Sequence[str], text: str, *, loose: bool = False
    ) -> Optional[MeasuredEase]:
        """The grade ``text`` earns by ``card``'s Typing bands; None in a band set to "No"."""
        settings = self._settings(card)
        answers = [answer for answer in expected if answer.strip()]
        if settings is None or not answers:
            return None
        measure = TypedMeasure.closest(
            answers,
            text,
            case_sensitive=getattr(settings, "case_sensitive", True) is not False,
            loose=loose,
        )
        given = measure.good + measure.bad > 0
        self._log_typed(
            card,
            result_code(
                measure.good > 0, measure.bad > 0, given and measure.missed > 0
            ),
        )
        adjusted = self._adjust(card, GradeSource.TYPED, measure.ratio)
        ease = GradingBands.from_settings(settings).ease_for(adjusted.final)
        if ease is None:
            return None
        return MeasuredEase(ease, adjusted.final, GradeSource.TYPED, adjusted=adjusted)

    def choice(self, card: Any, right: bool, elapsed_ms: int) -> Optional[MeasuredEase]:
        """The grade one pick earns by ``card``'s Choice bands, slow deduction included."""
        settings = self._settings(card)
        if settings is None:
            return None
        event = AnswerEvent(int(card.id), CHOICE, int(right), 1, max(0, elapsed_ms))
        bands = ChoiceBands.from_settings(settings)
        graded = bands.grade(event)
        if graded is None:
            return None
        self._log_choice(card, event)
        adjusted = self._adjust(card, GradeSource.CHOICE, graded.score)
        return MeasuredEase(
            bands.ease_for(adjusted.final),
            adjusted.final,
            GradeSource.CHOICE,
            graded.raw,
            graded.deductions,
            adjusted=adjusted,
        )

    def share(self, card: Any, share: float) -> Optional[MeasuredEase]:
        """The grade a share right earns by ``card``'s Choice bands; no statistics are kept."""
        settings = self._settings(card)
        if settings is None:
            return None
        raw = max(0.0, min(1.0, share))
        adjusted = self._adjust(card, GradeSource.CHOICE, raw)
        ease = ChoiceBands.from_settings(settings).ease_for(adjusted.final)
        return MeasuredEase(
            ease, adjusted.final, GradeSource.CHOICE, raw, adjusted=adjusted
        )
