"""Grading a spoken answer from its key-phrase coverage — only when the learner asks (pure).

Off by default: a spoken answer is shown and compared, and the button the learner presses
stands. With "Grade spoken answers" on, the share of the card's KEY PHRASES covered
(paraphrases Tier 2 accepted before the answer included) becomes a MEASURED grade through the
ease pipeline, like a typed answer's accuracy (ADR-023), on any card it heard an answer on
(ADR-095). A card without key phrases is never graded: the overlap with the model answer's
words is shown, but it says too little about whether the answer was right to teach FSRS
anything. Three cutoffs make four bands, and every band always grades:

* score >= ``easy_from`` (default 0.95) -> Easy;
* score >= ``good_from`` (default 0.8) -> Good;
* score >= ``hard_from`` (default 0.5) -> Hard;
* below -> Again.

Tier 3's opinion and Tier 2's whole-answer similarity are never graded. An EMPTY answer (a
hands-free take that heard nothing in time) is Again, key phrases or not: nothing was recalled.
A short answer's matching verdict adjusts the score (:meth:`CoverageGrader.scored`), and the
score pays the help declared for the card and any self-correction penalty, ``score × (1 − p)``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.components.config.fields import Band, Bands
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t
from omnia.core.reviewer.ease_pipeline import (
    EASE_NAMES,
    AnswerPenalties,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    AMBIGUOUS,
    SELF_CORRECTED,
)

if TYPE_CHECKING:
    from omnia.plugins.reviewing.voice_answer.cards.match_setup import MatchSetup

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3
EASE_EASY = 4
#: The self-correction penalty by default: a full answer found after one wrong try scores
#: 100% × (1 − 0.25) = 75%, in the Hard band (50% up to Good's 80%), as before the setting.
SELF_CORRECTION_PENALTY = 0.25
#: What a self-correction and the declared help are called where a score shows its deductions.
SELF_CORRECTION = Text("self-correction", "tự sửa")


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
    #: What a self-corrected answer's score pays (0..1).
    self_correction_penalty: float = SELF_CORRECTION_PENALTY
    #: Whether it is paid once per wrong try (``1 − (1 − p)ⁿ``), else once.
    penalty_per_try: bool = False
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
        """The grader for Voice Answer's settings (its cutoffs and self-correction penalty)."""
        return cls(
            settings.hard_from,
            settings.good_from,
            settings.easy_from,
            max(0.0, min(1.0, float(settings.self_correction_penalty))),
            bool(settings.penalty_per_try),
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

    def scored(
        self,
        report: CoverageReport,
        setup: Optional[MatchSetup] = None,
        helped: float = 0.0,
    ) -> MeasuredEase:
        """The measured grade of a report with a key-phrase score, its deductions shown.

        A short answer (a word, a phrase, a sentence) carries the matching strategy's verdict
        (``CoverageReport.attempt``, :mod:`.strategies`):

        * fluent -> the better of the coverage and the strategy's own (an ASR near-miss the
          strategy accepted counts as said);
        * self-corrected -> that score, less the self-correction penalty (once, or once per
          wrong try with "per extra try"), then banded as any score;
        * a guess (ambiguous: a competing answer, too many tries, too many words) -> Again;
        * not said, or no verdict -> the coverage.

        The score also pays ``helped``, the help declared for the card; every deduction is
        ``score × (1 − p)``, combined as independent ones (``AnswerPenalties.combined``).
        ``setup`` is the card's own (Fields per note type › Advanced), else these settings.
        """
        raw = report.grade_score or 0.0
        attempt = report.attempt
        if attempt is not None and attempt.verdict == AMBIGUOUS:
            return MeasuredEase(EASE_AGAIN, 0.0, GradeSource.SPOKEN)
        deductions: list[tuple[str, float]] = []
        if attempt is not None and attempt.accepted:
            raw = max(raw, attempt.coverage)
            if attempt.verdict == SELF_CORRECTED:
                penalty = self.self_correction(attempt.repairs, setup)
                if penalty > 0:
                    deductions.append((SELF_CORRECTION, penalty))
        if helped > 0:
            deductions.append((AnswerPenalties.LABEL, helped))
        paid = AnswerPenalties.combined(value for _label, value in deductions)
        score = raw * (1.0 - paid)
        return MeasuredEase(
            self.ease_for(score), score, GradeSource.SPOKEN, raw, tuple(deductions)
        )

    def self_correction(
        self, repairs: int, setup: Optional[MatchSetup] = None
    ) -> float:
        """What a self-corrected answer with ``repairs`` wrong tries pays (0..1)."""
        penalty, per_try = (
            (setup.penalty, setup.per_try)
            if setup is not None
            else (self.self_correction_penalty, self.penalty_per_try)
        )
        tries = max(repairs, 1) if per_try else 1
        return AnswerPenalties.combined([penalty] * tries)

    def measure(
        self,
        report: Optional[CoverageReport],
        *,
        empty: bool = False,
        setup: Optional[MatchSetup] = None,
        helped: float = 0.0,
    ) -> Optional[MeasuredEase]:
        """The measured grade of an answer to a card with key phrases (None: not graded).

        An empty answer is Again; a report without a key-phrase score (a language the check
        cannot split into words) grades nothing.
        """
        if empty:
            return MeasuredEase(EASE_AGAIN, 0.0, GradeSource.SPOKEN)
        if report is None or report.grade_score is None:
            return None
        return self.scored(report, setup, helped)

    def bands(self) -> str:
        """The bands, in words, for Grading Status' tip."""
        return GraderStatus.band_words(
            EASE_NAMES[EASE_AGAIN],
            [
                (min(self.hard_from, self.good_from), EASE_NAMES[EASE_HARD]),
                (self.good_from, EASE_NAMES[EASE_GOOD]),
                (max(self.easy_from, self.good_from), EASE_NAMES[EASE_EASY]),
            ],
        )

    def measured_status(
        self,
        plugin_id: str,
        name: str,
        report: Optional[CoverageReport],
        *,
        empty: bool = False,
        setup: Optional[MatchSetup] = None,
        helped: float = 0.0,
    ) -> Optional[GraderStatus]:
        """What :meth:`measure` will do, said for Grading Status (None: nothing graded)."""
        if empty:
            return self.empty_status(plugin_id, name)
        if report is None or report.grade_score is None:
            return None
        return self.status(plugin_id, name, report, setup, helped)

    def status(
        self,
        plugin_id: str,
        name: str,
        report: Optional[CoverageReport],
        setup: Optional[MatchSetup] = None,
        helped: float = 0.0,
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
        measured = self.scored(report, setup, helped)
        ease = int(measured)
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
            bands=self.bands(),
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
