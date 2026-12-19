"""The spoken score's knobs, for one card (pure).

Every factor always counts; a hesitation cost of 0 leaves hesitation out. The knobs are the
Spoken score group's (right before Grading), which a note type or one card of it may have its own of;
the speed factor's end is the Recording setting "Wait for you to speak", and the word-match
threshold is Answer matching's.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import (
    CAP,
    COST,
    LONG_PAUSE_S,
)
from omnia.plugins.reviewing.voice_answer.matching.score.speed import (
    GRACE_PER_EXTRA_PHRASE_S,
    GRACE_S,
    SLOW_FLOOR,
    WAIT_S,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import ACCEPT


@dataclass(frozen=True)
class ScoreOptions:
    """The spoken score's knobs.

    Attributes:
        word_match: The similarity at which a heard word counts.
        grace_s / grace_per_extra_phrase_s / slow_floor / wait_s: The speed factor's curve.
        hesitation_cost / hesitation_cap: What each extra hesitation costs, and the most.
        hesitation_long_pause_s: A pause longer than this (seconds) is a hesitation.
    """

    word_match: float = ACCEPT
    grace_s: float = GRACE_S
    grace_per_extra_phrase_s: float = GRACE_PER_EXTRA_PHRASE_S
    slow_floor: float = SLOW_FLOOR
    wait_s: float = WAIT_S
    hesitation_cost: float = COST
    hesitation_cap: float = CAP
    hesitation_long_pause_s: float = LONG_PAUSE_S

    @classmethod
    def from_settings(cls, settings: Any) -> ScoreOptions:
        """The options of Voice Answer's ``settings``."""
        return cls(
            word_match=float(settings.word_match),
            grace_s=float(settings.grace_seconds),
            grace_per_extra_phrase_s=float(settings.grace_per_extra_phrase_seconds),
            slow_floor=float(settings.slow_floor),
            wait_s=float(settings.start_timeout_seconds),
            hesitation_cost=float(settings.hesitation_cost),
            hesitation_cap=float(settings.hesitation_cap),
            hesitation_long_pause_s=float(settings.hesitation_long_pause_seconds),
        )
