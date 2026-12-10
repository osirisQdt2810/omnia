"""Grading a spoken answer from its key-phrase coverage — only when the learner asks (pure).

Off by default: a spoken answer is shown and compared, and the button the learner presses
stands. With "Grade spoken answers" on, the share of the card's KEY PHRASES covered
(paraphrases Tier 2 accepted before the answer included) becomes a MEASURED grade through the
ease pipeline, like a typed answer's accuracy (ADR-023), on any card it heard an answer on
(ADR-095). A card without key phrases is never graded: the overlap with the model answer's
words is shown, but it says too little about whether the answer was right to teach FSRS
anything. No help penalty is applied: the score is the coverage alone. Three cutoffs make four
bands, and every band always grades:

* score >= ``easy_from`` (default 0.95) -> Easy;
* score >= ``good_from`` (default 0.8) -> Good;
* score >= ``hard_from`` (default 0.5) -> Hard;
* below -> Again.

Tier 3's opinion and Tier 2's whole-answer similarity are never graded. An EMPTY answer (a
hands-free take that heard nothing in time) is Again, key phrases or not: nothing was recalled.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import (
    EASE_NAMES,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3
EASE_EASY = 4


@dataclass(frozen=True)
class CoverageGrader:
    """Maps a coverage score to an ease, through three cutoffs low to high.

    Out-of-order cutoffs are read around ``good_from``, as the settings track draws them: a
    ``hard_from`` above it is read as ``good_from`` (no Hard band), an ``easy_from`` below it as
    ``good_from`` (no Good band). Not refused: the values are synced settings, and a grader that
    refuses to load is worse.
    """

    hard_from: float = 0.5
    good_from: float = 0.8
    easy_from: float = 0.95

    @classmethod
    def from_settings(cls, settings: Any) -> CoverageGrader:
        """The grader for Voice Answer's settings (its three coverage cutoffs)."""
        return cls(settings.hard_from, settings.good_from, settings.easy_from)

    @classmethod
    def if_enabled(cls, settings: Any) -> Optional[CoverageGrader]:
        """The grader for ``settings``, or None when they do not grade from coverage.

        A note type may grade where the feature does not, or the other way round (ADR-090).
        """
        return cls.from_settings(settings) if settings.grade_from_coverage else None

    def ease_for(self, score: float) -> int:
        """The ease for a ``0.0``-``1.0`` score."""
        if score >= max(self.easy_from, self.good_from):
            return EASE_EASY
        if score >= self.good_from:
            return EASE_GOOD
        if score >= min(self.hard_from, self.good_from):
            return EASE_HARD
        return EASE_AGAIN

    def measure(
        self, report: Optional[CoverageReport], *, empty: bool = False
    ) -> Optional[MeasuredEase]:
        """The measured grade of an answer to a card with key phrases (None: not graded).

        An empty answer is Again; a report without a key-phrase score (a language the check
        cannot split into words) grades nothing.
        """
        if empty:
            return MeasuredEase(EASE_AGAIN, 0.0, GradeSource.SPOKEN)
        if report is None or (score := report.grade_score) is None:
            return None
        return MeasuredEase(self.ease_for(score), score, GradeSource.SPOKEN)

    def measured_status(
        self,
        plugin_id: str,
        name: str,
        report: Optional[CoverageReport],
        *,
        empty: bool = False,
    ) -> Optional[GraderStatus]:
        """What :meth:`measure` will do, said for Grading Status (None: nothing graded)."""
        if empty:
            return self.empty_status(plugin_id, name)
        if report is None or report.grade_score is None:
            return None
        return self.status(plugin_id, name, report)

    def status(
        self,
        plugin_id: str,
        name: str,
        report: Optional[CoverageReport],
    ) -> GraderStatus:
        """What grading will do to the card on screen (waiting, or the measured grade)."""
        # The grader's tag beside Typing → "Gõ": a spoken answer, not a TTS "Voice" ("Giọng").
        label = t("Voice", "Nói")  # i18n: keep
        if report is None or report.grade_score is None:
            return GraderStatus(
                plugin_id,
                name,
                label,
                t("waiting for a spoken answer", "đang chờ câu trả lời nói"),
                t(
                    "Speak your answer; its key-phrase coverage will set the grade.",
                    "Hãy nói câu trả lời; độ bao phủ cụm từ khóa sẽ quyết định điểm.",
                ),
            )
        ease = self.ease_for(report.grade_score)
        return GraderStatus(
            plugin_id,
            name,
            label,
            t("measured: {grade}", "đã đo: {grade}", grade=EASE_NAMES[ease]),
            t(
                "{summary}; this replaces the button you press.",
                "{summary}; điểm này thay cho nút bạn nhấn.",
                summary=report.summary(),
            ),
        )

    @staticmethod
    def empty_status(plugin_id: str, name: str) -> GraderStatus:
        """An empty answer (a hands-free take that heard nothing): Again, key phrases or not."""
        return GraderStatus(
            plugin_id,
            name,
            t("Voice", "Nói"),  # i18n: keep
            t("measured: {grade}", "đã đo: {grade}", grade=EASE_NAMES[EASE_AGAIN]),
            t(
                "Nothing was said; this replaces the button you press.",
                "Bạn không nói gì; điểm này thay cho nút bạn nhấn.",
            ),
        )
