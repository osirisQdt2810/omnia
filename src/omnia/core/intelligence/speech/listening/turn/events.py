"""What the turn detector reports: speech started, the turn ended, or nothing was said (pure)."""

from __future__ import annotations

from dataclasses import dataclass

SPEECH_STARTED = "speech_started"
TURN_ENDED = "turn_ended"
NO_SPEECH = "no_speech"
#: Why a turn ended.
SILENCE = "silence"
MAX_DURATION = "max_duration"


@dataclass(frozen=True)
class TurnEvent:
    """What the detector found, and when (milliseconds of audio since listening began).

    Attributes:
        kind: :data:`SPEECH_STARTED`, :data:`TURN_ENDED` or :data:`NO_SPEECH`.
        at_ms: When it happened. A start is placed where its sound began, not where it was
            confirmed; an end where the turn was ended (after the silence).
        reason: For :data:`TURN_ENDED`, :data:`SILENCE` or :data:`MAX_DURATION`.
    """

    kind: str
    at_ms: int
    reason: str = ""
