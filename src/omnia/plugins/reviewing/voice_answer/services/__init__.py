"""Voice Answer's orchestration: one spoken answer, from the microphone to the answer side.

* :mod:`.controller` — :class:`VoiceController`: record, transcribe and deliver for the card on
  screen, and keep each card's :class:`VoiceResult` for the answer side and the grader. It
  owns the domain objects and talks to Anki only through the integration bridge.
* :mod:`.hands_free` — :class:`HandsFreeController`: the same controller answering in turns on
  its own (Auto mode): it waits for the card's audio, listens, and ends the turn after a pause.

The live microphone, endpointed off the main thread (``TurnListener``), is the speech input
seam's (``core/speech_input``).
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.services.controller import (
    MAX_RECORDING_MS,
    MEANING_ENGLISH_ONLY,
    STOP_WATCHDOG_MS,
    VoiceController,
    VoiceResult,
)
from omnia.plugins.reviewing.voice_answer.services.hands_free import (
    LISTEN_GRACE_MS,
    SETTLE_MS,
    HandsFreeController,
)

__all__ = [
    "LISTEN_GRACE_MS",
    "MAX_RECORDING_MS",
    "MEANING_ENGLISH_ONLY",
    "SETTLE_MS",
    "STOP_WATCHDOG_MS",
    "HandsFreeController",
    "VoiceController",
    "VoiceResult",
]
