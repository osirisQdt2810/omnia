"""Grading a speaking card from its key-phrase coverage — only when the learner asks (pure).

Off by default: a spoken answer is shown and compared, and the button the learner presses
stands. With "grade speaking cards from coverage" on, the share of KEY PHRASES covered
(paraphrases Tier 2 accepted before the answer included) becomes a MEASURED grade through the
ease pipeline, like a typed answer's accuracy (ADR-023). A note without key phrases is never
graded: the overlap with the model answer's words is shown, but it says too little about
whether the answer was right to teach FSRS anything:

* score >= ``good_from`` (default 0.8) -> Good;
* score >= ``hard_from`` (default 0.5) -> Hard;
* below -> Again.

Never Easy: covering the key phrases says the answer was complete, not that it was effortless.
Tier 3's opinion and Tier 2's whole-answer similarity are never graded. An EMPTY answer (a
hands-free take that heard nothing in time) is Again, key phrases or not: nothing was recalled.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.core.language.i18n import t
from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GraderStatus
from omnia.plugins.reviewing.voice_answer.domain.check.coverage import CoverageReport

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3


@dataclass(frozen=True)
class CoverageGrader:
    """Maps a coverage score to an ease.

    A ``hard_from`` above ``good_from`` is read as ``good_from`` (no Hard band) rather than
    refused: the values are synced settings, and a grader that refuses to load is worse.
    """

    good_from: float = 0.8
    hard_from: float = 0.5

    def ease_for(self, score: float) -> int:
        """The ease for a ``0.0``-``1.0`` score."""
        if score >= self.good_from:
            return EASE_GOOD
        if score >= min(self.hard_from, self.good_from):
            return EASE_HARD
        return EASE_AGAIN

    def status(
        self, plugin_id: str, name: str, report: Optional[CoverageReport]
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
