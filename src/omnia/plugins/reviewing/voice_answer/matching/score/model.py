"""The spoken score: its four factors, composed (pure).

``score = correctness × speed × (1 − hesitation) × (1 − self-correction)``. The ease pipeline
then applies the adjustments declared for the showing (ADR-112), and the grade bands map the
result to an ease. A guess (a
competing answer said, too many tries or words) scores 0, whatever its factors.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Optional

from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.matching.score.correctness import Correctness
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import (
    HesitationFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.options import ScoreOptions
from omnia.plugins.reviewing.voice_answer.matching.score.self_correction import (
    SelfCorrectionFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.speed import SpeedFactor
from omnia.plugins.reviewing.voice_answer.matching.score.spoken import (
    SpokenAnswer,
    SpokenScore,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies import AMBIGUOUS


class ScoreModel:
    """The factors of one card's spoken score.

    Args:
        options: The factors' knobs.
        self_correction_penalty: What a self-correction pays, 0..1.
        penalty_per_try: Whether it is paid once per wrong try.
    """

    def __init__(
        self,
        options: ScoreOptions,
        self_correction_penalty: float,
        penalty_per_try: bool = False,
    ) -> None:
        self._options = options
        self._correctness = Correctness(word_match=options.word_match)
        self._speed = SpeedFactor(
            options.grace_s,
            options.slow_floor,
            options.grace_per_extra_phrase_s,
            options.wait_s,
        )
        self._hesitation = HesitationFactor(
            options.hesitation_cost,
            options.hesitation_cap,
            options.hesitation_long_pause_s,
        )
        self._self_correction = SelfCorrectionFactor(
            self_correction_penalty, per_try=penalty_per_try
        )

    def score(
        self,
        report: CoverageReport,
        answer: Optional[SpokenAnswer] = None,
    ) -> SpokenScore:
        """The score of ``report`` (and of ``answer``, when known), its parts kept."""
        attempt = report.attempt
        if attempt is not None and attempt.verdict == AMBIGUOUS:
            return SpokenScore(guess=True)
        answer = answer or SpokenAnswer()
        phrases = len(report.phrases)
        hesitations = 0
        hesitation = 0.0
        # A cost of 0 leaves hesitation out: nothing is counted, nothing shown.
        if self._options.hesitation_cost > 0 and answer.transcript:
            hesitations = self._hesitation.count(
                answer.transcript, answer.words, answer.language
            )
            hesitation = self._hesitation.penalty(hesitations, phrases)
        return SpokenScore(
            correctness=self._correctness.value(report, answer),
            speed=self._speed.value(answer.latency_s, phrases),
            hesitation=hesitation,
            hesitations=hesitations,
            self_correction=self._self_correction.penalty(attempt, phrases),
        )
