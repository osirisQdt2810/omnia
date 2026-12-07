"""Voice Answer's orchestration: one spoken answer, from the microphone to the answer side.

* ``controller`` — :class:`VoiceController`: record, transcribe and deliver for the card on
  screen, and keep each card's result for the answer side and the grader. It owns the domain
  objects and talks to Anki only through the integration bridge.
* ``hands_free`` — :class:`HandsFreeController`: the same controller answering in turns on its
  own (Auto mode): it waits for the card's audio, listens, and ends the turn after a pause.
* ``voice_result`` — :class:`VoiceResult`, what one spoken answer produced for its card.
* ``check_tiers`` — :class:`CheckTiers`, the meaning and AI-feedback tiers, merged as they land.
* ``take_feedback`` — :class:`TakeFeedback`, what the 🎤 button and a tooltip say about a take.
* ``pronunciation`` — the Pronunciation check: a take kept for replay, re-checked by a model.

The live microphone, endpointed off the main thread (``TurnListener``), is the speech input
seam's (``core/intelligence/speech/listening``).
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.services.check_tiers import (
    MEANING_ENGLISH_ONLY,
)
from omnia.plugins.reviewing.voice_answer.services.controller import (
    MAX_RECORDING_MS,
    STOP_WATCHDOG_MS,
    VoiceController,
)
from omnia.plugins.reviewing.voice_answer.services.hands_free import (
    LISTEN_GRACE_MS,
    SETTLE_MS,
    HandsFreeController,
)
from omnia.plugins.reviewing.voice_answer.services.voice_result import VoiceResult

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
