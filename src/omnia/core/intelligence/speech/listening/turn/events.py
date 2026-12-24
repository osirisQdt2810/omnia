"""What the turn detector reports: speech started, the turn ended, or nothing was said (pure).

A listen that asks for them (``Endpointing.pause_ms``) also hears of each short pause after
speech (:data:`PAUSED`), which ends nothing. The live listener adds :data:`READY` in front: from
then on a word said is heard.
"""

from __future__ import annotations

from dataclasses import dataclass

#: The microphone sends sound and the room is measured: speech can start the turn now.
READY = "ready"
SPEECH_STARTED = "speech_started"
TURN_ENDED = "turn_ended"
NO_SPEECH = "no_speech"
#: A short pause after speech while the turn goes on (only when the listen asks for them).
PAUSED = "paused"
#: Why a turn ended.
SILENCE = "silence"
MAX_DURATION = "max_duration"
#: The start timeout came with no confirmed start, but loud sound was heard: transcribe it.
LOUD_AT_TIMEOUT = "loud_at_timeout"


@dataclass(frozen=True)
class TurnEvent:
    """What the detector found, and when (milliseconds of audio since listening began).

    Attributes:
        kind: :data:`READY`, :data:`SPEECH_STARTED`, :data:`TURN_ENDED`, :data:`NO_SPEECH`
            or :data:`PAUSED`.
        at_ms: When it happened. A start is placed where its sound began, not where it was
            confirmed; an end where the turn was ended (after the silence); a pause where its
            silence reached the listen's ``pause_ms``.
        reason: For :data:`TURN_ENDED`, :data:`SILENCE`, :data:`MAX_DURATION` or
            :data:`LOUD_AT_TIMEOUT`.
    """

    kind: str
    at_ms: int
    reason: str = ""
