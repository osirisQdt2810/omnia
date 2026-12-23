"""Grading a spoken answer from its key phrases — only when the learner asks (pure).

Off by default: the button the learner presses stands. With "Grade spoken answers" on, the
spoken score becomes a MEASURED grade through the ease pipeline (ADR-023), on any card it heard
an answer on, typing box or not (ADR-095); only a language the check cannot split into words
is never graded. Three cutoffs make four bands, and every band always grades:

* score >= ``easy_from`` (default 0.95) -> Easy;
* score >= ``good_from`` (default 0.8) -> Good;
* score >= ``hard_from`` (default 0.5) -> Hard;
* below -> Again.

The score is the spoken score (:mod:`.score`): ``correctness × speed × (1 − hesitation) × (1 −
self-correction)``, then the adjustments declared for a spoken answer (a hint's penalty, a
Level-2 reward: ``adjust``, the ease pipeline's, ADR-112); a guess scores 0. Its
correctness is the answer's one judgement (:class:`.judging.Judgement`, the one the spoken
verdict reads): 1.0 for the answer said word for word, else the higher of the answer match
(a short answer's strategy score) and the units' mean (its key phrases, or a long answer
without them taken whole, each lined up; paraphrases Tier 2 accepted count).

Tier 3's opinion and Tier 2's whole-answer similarity are never graded. An EMPTY answer (a
hands-free take that heard nothing in time) is Again: nothing was recalled.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, ClassVar, Optional

from omnia.core.components.config.fields import Band, Bands
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t
from omnia.core.reviewer.ease_pipeline import (
    EASE_NAMES,
    AdjustedScore,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.matching.judging import Judgement
from omnia.plugins.reviewing.voice_answer.matching.score import (
    CORRECT,
    SELF_CORRECTION,
    SELF_CORRECTION_PENALTY,
    ScoreModel,
    ScoreOptions,
    SpokenAnswer,
)

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3
EASE_EASY = 4
__all__ = ["SELF_CORRECTION", "SELF_CORRECTION_PENALTY"]

#: What adjusts a spoken score: the ease pipeline's ``adjust`` for the card, bound to a spoken
#: answer. Graded outside the pipeline (a test, a preview of the bands), nothing adjusts it.
Adjust = Callable[[float], AdjustedScore]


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
    #: The spoken score's factors and their knobs.
    options: ScoreOptions = field(default_factory=ScoreOptions)
    #: The three cutoffs and the four bands between them, drawn as ONE track in the settings.
    #: Every band is fixed (no key): unlike Answer Grading's, none can be switched to "No", so
    #: each always grades. The tones follow Anki's answer buttons (Again red … Easy blue).
    BANDS: ClassVar[Bands] = Bands(
        title=Text(
            "Grade bands for spoken answers", "Các dải điểm cho câu trả lời nói"
        ),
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
            ScoreOptions.from_settings(settings),
        )

    def ease_for(self, score: float) -> int:
        """The ease for a ``0.0``-``1.0`` score (each cutoff inclusive: Easy from 1.0 is a
        perfect score only)."""
        reaches = GraderStatus.reaches
        if reaches(score, max(self.easy_from, self.good_from)):
            return EASE_EASY
        if reaches(score, self.good_from):
            return EASE_GOOD
        if reaches(score, min(self.hard_from, self.good_from)):
            return EASE_HARD
        return EASE_AGAIN

    def scored(
        self,
        report: CoverageReport,
        *,
        spoken: Optional[SpokenAnswer] = None,
        adjust: Adjust = AdjustedScore.unchanged,
    ) -> MeasuredEase:
        """The measured grade of a report with a key-phrase score, its parts shown.

        The spoken score (:class:`.score.ScoreModel`) of ``report`` and ``spoken`` (the whole
        transcript, the latency; None: the report alone), adjusted (``adjust``), banded. Its
        correctness is the raw score; speed, hesitation and self-correction are the
        deductions, each ``score × (1 − p)``.
        """
        spoken_score = self.model().score(report, spoken)
        if spoken_score.guess:
            return self.missed(adjust)
        adjusted = adjust(spoken_score.score)
        return MeasuredEase(
            self.ease_for(adjusted.final),
            adjusted.final,
            GradeSource.SPOKEN,
            spoken_score.correctness,
            tuple(spoken_score.deductions(SELF_CORRECTION)),
            CORRECT,
            adjusted,
        )

    def missed(self, adjust: Adjust = AdjustedScore.unchanged) -> MeasuredEase:
        """A guess or an empty answer: it scores 0, which only a reward lifts.

        Again whatever the bands, unless an adjustment lifted the score (a Level-2 reward):
        then the bands grade it like any other score.
        """
        adjusted = adjust(0.0)
        ease = self.ease_for(adjusted.final) if adjusted.final > 0 else EASE_AGAIN
        return MeasuredEase(ease, adjusted.final, GradeSource.SPOKEN, adjusted=adjusted)

    def model(self) -> ScoreModel:
        """The spoken score's factors, from the grader's options."""
        return ScoreModel(
            self.options, self.self_correction_penalty, self.penalty_per_try
        )

    def measure(
        self,
        report: Optional[CoverageReport],
        *,
        empty: bool = False,
        spoken: Optional[SpokenAnswer] = None,
        adjust: Adjust = AdjustedScore.unchanged,
    ) -> Optional[MeasuredEase]:
        """The measured grade of an answer (None: not graded).

        An empty answer scores 0 (:meth:`missed`); a report with nothing to grade by (no key
        phrases and no short answer, or a language the check cannot split into words) grades
        nothing.
        """
        if empty:
            return self.missed(adjust)
        if report is None or Judgement.of(report).correctness is None:
            return None
        return self.scored(report, spoken=spoken, adjust=adjust)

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
        spoken: Optional[SpokenAnswer] = None,
        adjust: Adjust = AdjustedScore.unchanged,
    ) -> Optional[GraderStatus]:
        """What :meth:`measure` will do, said for Grading Status (None: nothing graded)."""
        if empty:
            return self.empty_status(plugin_id, name, self.missed(adjust))
        if report is None or Judgement.of(report).correctness is None:
            return None
        return self.status(plugin_id, name, report, spoken=spoken, adjust=adjust)

    @staticmethod
    def label() -> str:
        """The grader's tag in Grading Status, beside Typing's "Gõ"."""
        # A spoken answer, not a TTS "Voice" ("Giọng").
        return t("Voice", "Nói")  # i18n: keep

    def status(
        self,
        plugin_id: str,
        name: str,
        report: Optional[CoverageReport],
        *,
        spoken: Optional[SpokenAnswer] = None,
        adjust: Adjust = AdjustedScore.unchanged,
    ) -> GraderStatus:
        """What grading will do to the card on screen (waiting, or the measured grade, with
        its breakdown: "correct 100% × speed 0.92 = 92% → Good")."""
        label = self.label()
        if report is None or Judgement.of(report).correctness is None:
            return GraderStatus(
                plugin_id,
                name,
                label,
                t("waiting for a spoken answer", "đang chờ câu trả lời nói"),
                t(
                    "Speak your answer; its key phrases, or how closely it matches the "
                    "answer, will set the grade.",
                    "Hãy nói câu trả lời; các cụm từ khóa, hoặc mức khớp với đáp án, sẽ quyết "
                    "định điểm.",
                ),
            )
        spoken_score = self.model().score(report, spoken)
        graded = (
            self.missed(adjust)
            if spoken_score.guess
            else self.scored(report, spoken=spoken, adjust=adjust)
        )
        ease = int(graded)
        note = report.attempt.note() if report.attempt is not None else ""
        worked = ""
        adjusted = graded.adjusted.words() if graded.adjusted is not None else ""
        # Worked out only when it says more than the coverage: a factor cost something, the
        # showing adjusted it, or a near word scored less than the covered share.
        if (
            spoken_score.deductions(SELF_CORRECTION)
            or adjusted
            or not (
                GraderStatus.reaches(
                    spoken_score.correctness, report.summary_score or 0
                )
                and GraderStatus.reaches(
                    report.summary_score or 0, spoken_score.correctness
                )
            )
        ):
            breakdown = spoken_score.breakdown(SELF_CORRECTION)
            if adjusted:
                # As Grading Status says it: the adjustments, then the final score only.
                final = AdjustedScore.percent(graded.score)
                worked = f"{adjusted} → {final} · {EASE_NAMES[ease]}"
            elif breakdown:
                worked = f"{breakdown} → {EASE_NAMES[ease]}"
        summary = i18n.join(" · ", [p for p in (report.summary(), note, worked) if p])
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
    def empty_status(
        plugin_id: str, name: str, graded: Optional[MeasuredEase] = None
    ) -> GraderStatus:
        """An empty answer (a hands-free take that heard nothing): it scores 0, Again unless
        a reward lifts it (``graded``, :meth:`missed`), key phrases or not."""
        ease = int(graded) if graded is not None else EASE_AGAIN
        return GraderStatus(
            plugin_id,
            name,
            CoverageGrader.label(),
            t("measured: {grade}", "đã đo: {grade}", grade=EASE_NAMES[ease]),
            t(
                "Nothing was said; this replaces the button you press.",
                "Bạn không nói gì; điểm này thay cho nút bạn nhấn.",
            ),
        )
