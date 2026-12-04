"""Voice Answer's orchestration: one spoken answer, from the microphone to the answer side.

* :mod:`.controller` — :class:`VoiceController`: record, transcribe and deliver for the card on
  screen, and keep each card's :class:`VoiceResult` for the answer side and the grader. It
  owns the domain objects and talks to Anki only through the integration bridge.
"""

from __future__ import annotations

from omnia.plugins.voice_answer.services.controller import (
    MAX_RECORDING_MS,
    MEANING_ENGLISH_ONLY,
    STOP_WATCHDOG_MS,
    VoiceController,
    VoiceResult,
)

__all__ = [
    "MAX_RECORDING_MS",
    "MEANING_ENGLISH_ONLY",
    "STOP_WATCHDOG_MS",
    "VoiceController",
    "VoiceResult",
]
