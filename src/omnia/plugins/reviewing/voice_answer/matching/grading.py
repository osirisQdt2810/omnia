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
A short answer's matching verdict adjusts the band (:meth:`CoverageGrader.graded`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.components.config.fields import Band, Bands
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t
from omnia.core.reviewer.ease_pipeline import (
    EASE_NAMES,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    AMBIGUOUS,
    FLUENT,
)

if TYPE_CHECKING:
    from omnia.plugins.reviewing.voice_answer.cards.match_setup import MatchSetup

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3
EASE_EASY = 4
#: ``self_corrected_grade``'s values: the highest grade of a self-corrected answer.
SELF_CORRECTED_GRADES = {"hard": EASE_HARD, "good": EASE_GOOD}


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
    #: The highest grade of a self-corrected answer.
    self_corrected: int = EASE_HARD
    #: Repairs per extra step down of a self-corrected answer (0: none).
    repair_step: int = 0
    #: The three cutoffs and the four bands between them, drawn as ONE track in the settings.
    #: Every band is fixed (no key): unlike Answer Grading's, none can be switched to "No", so
    #: each always grades. The tones follow Anki's answer buttons (Again red … Easy blue).
    BANDS: ClassVar[Bands] = Bands(
        title=Text("Grade bands", "Các dải điểm"),
        cutoffs=("hard_from", "good_from", "easy_from"),
        bands=(
            Band("", "Again", tone="danger"),
            Band("", "Hard", tone="warning"),
            Band("", "Good", tone="success"),
            Band("", "Easy", tone="info"),
        ),
        # Nothing on this track switches off, so there is no "off" word to show.
        off_label="",
    )

    @classmethod
    def from_settings(cls, settings: Any) -> CoverageGrader:
        """The grader for Voice Answer's settings (its cutoffs and self-corrected grade).

        A ``self_corrected_grade`` this build does not know reads as Hard.
        """
        cap = SELF_CORRECTED_GRADES.get(settings.self_corrected_grade, EASE_HARD)
        step = getattr(settings, "repair_step", 0)
        return cls(
            settings.hard_from,
            settings.good_from,
            settings.easy_from,
            cap,
            step if isinstance(step, int) and step > 0 else 0,
        )

    @classmethod
    def if_enabled(cls, settings: Any) -> Optional[CoverageGrader]:
        """The grader for ``settings``, or None when they do not grade from coverage."""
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

    def graded(
        self, report: CoverageReport, setup: Optional[MatchSetup] = None
    ) -> tuple[int, float]:
        """``(ease, score)`` of a report with a key-phrase score, the strategy's verdict applied.

        A short answer (a word, a phrase, a sentence) carries the matching strategy's verdict
        (``CoverageReport.attempt``, :mod:`.strategies`):

        * fluent -> the band of the better of the coverage and the strategy's own (an ASR
          near-miss the strategy accepted counts as said);
        * self-corrected -> that band, but no higher than ``self_corrected_grade`` (Hard by
          default, or Good), then one step lower for every ``repair_step`` repairs (when
          set), never below Again;
        * a guess (ambiguous: a competing answer, too many tries, too many words) -> Again;
        * not said, or no verdict -> the coverage band, as before.

        ``setup`` is the card's own (Fields per note type › Advanced), else these settings.
        """
        score = report.grade_score or 0.0
        attempt = report.attempt
        if attempt is None or not (attempt.accepted or attempt.verdict == AMBIGUOUS):
            return self.ease_for(score), score
        if attempt.verdict == AMBIGUOUS:
            return EASE_AGAIN, 0.0
        score = max(score, attempt.coverage)
        if attempt.verdict == FLUENT:
            return self.ease_for(score), score
        cap, step = (
            (setup.self_corrected, setup.repair_step)
            if setup is not None
            else (self.self_corrected, self.repair_step)
        )
        steps = attempt.repairs // step if step else 0
        return max(EASE_AGAIN, min(self.ease_for(score), cap) - steps), score

    def measure(
        self,
        report: Optional[CoverageReport],
        *,
        empty: bool = False,
        setup: Optional[MatchSetup] = None,
    ) -> Optional[MeasuredEase]:
        """The measured grade of an answer to a card with key phrases (None: not graded).

        An empty answer is Again; a report without a key-phrase score (a language the check
        cannot split into words) grades nothing.
        """
        if empty:
            return MeasuredEase(EASE_AGAIN, 0.0, GradeSource.SPOKEN)
        if report is None or report.grade_score is None:
            return None
        ease, score = self.graded(report, setup)
        return MeasuredEase(ease, score, GradeSource.SPOKEN)

    def measured_status(
        self,
        plugin_id: str,
        name: str,
        report: Optional[CoverageReport],
        *,
        empty: bool = False,
        setup: Optional[MatchSetup] = None,
    ) -> Optional[GraderStatus]:
        """What :meth:`measure` will do, said for Grading Status (None: nothing graded)."""
        if empty:
            return self.empty_status(plugin_id, name)
        if report is None or report.grade_score is None:
            return None
        return self.status(plugin_id, name, report, setup)

    def status(
        self,
        plugin_id: str,
        name: str,
        report: Optional[CoverageReport],
        setup: Optional[MatchSetup] = None,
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
        ease, _score = self.graded(report, setup)
        note = report.attempt.note() if report.attempt is not None else ""
        summary = i18n.join(" · ", [p for p in (report.summary(), note) if p])
        return GraderStatus(
            plugin_id,
            name,
            label,
            t("measured: {grade}", "đã đo: {grade}", grade=EASE_NAMES[ease]),
            t(
                "{summary}; this replaces the button you press.",
                "{summary}; điểm này thay cho nút bạn nhấn.",
                summary=summary,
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
