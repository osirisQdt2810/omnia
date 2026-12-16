"""Which factors of the spoken score are on, for one card (pure).

Each factor has its own switch in the Spoken score group under Grading (on by default), with its
knobs; all are global (no note type has its own). The speed factor's end is the Recording
setting "Wait for you to speak".

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.plugins.reviewing.voice_answer.matching.score.correctness import (
    PHRASE_FLOOR,
)
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import CAP, COST
from omnia.plugins.reviewing.voice_answer.matching.score.speed import (
    GRACE_PER_EXTRA_PHRASE_S,
    GRACE_S,
    SLOW_FLOOR,
    WAIT_S,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import ACCEPT


@dataclass(frozen=True)
class ScoreOptions:
    """The spoken score's factors and their knobs.

    Attributes:
        graded_correctness: Key phrases earn partial credit (else 100% or 0%).
        score_speed: The speed factor counts.
        score_hesitation: Hesitations beyond the allowance cost.
        self_correction_per_phrase: A self-correction costs its phrase's share only.
        word_match: The similarity at which a heard word counts.
        phrase_floor: The least share of a longer phrase that earns credit.
        grace_s / grace_per_extra_phrase_s / slow_floor / wait_s: The speed factor's curve.
        hesitation_cost / hesitation_cap: What each extra hesitation costs, and the most.
    """

    graded_correctness: bool = True
    score_speed: bool = True
    score_hesitation: bool = True
    self_correction_per_phrase: bool = True
    word_match: float = ACCEPT
    phrase_floor: float = PHRASE_FLOOR
    grace_s: float = GRACE_S
    grace_per_extra_phrase_s: float = GRACE_PER_EXTRA_PHRASE_S
    slow_floor: float = SLOW_FLOOR
    wait_s: float = WAIT_S
    hesitation_cost: float = COST
    hesitation_cap: float = CAP

    @classmethod
    def from_settings(cls, settings: Any) -> ScoreOptions:
        """The options of Voice Answer's ``settings``."""
        return cls(
            graded_correctness=bool(settings.graded_correctness),
            score_speed=bool(settings.score_speed),
            score_hesitation=bool(settings.score_hesitation),
            self_correction_per_phrase=bool(settings.self_correction_per_phrase),
            word_match=float(settings.word_match),
            phrase_floor=float(settings.phrase_credit_floor),
            grace_s=float(settings.grace_seconds),
            grace_per_extra_phrase_s=float(settings.grace_per_extra_phrase_seconds),
            slow_floor=float(settings.slow_floor),
            wait_s=float(settings.start_timeout_seconds),
            hesitation_cost=float(settings.hesitation_cost),
            hesitation_cap=float(settings.hesitation_cap),
        )
