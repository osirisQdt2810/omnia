"""Hands-free listening: one listen that ends by itself, and when to listen again.

* :mod:`.listen` — :class:`HandsFreePipeline`, one listen on the live input routed to a
  surface's :class:`TurnHooks`, guarded by the clock as well as by the audio.
* :mod:`.rearm` — :class:`Rearm`, whether a listen may open again by itself (how many times, how
  long without speech).
* :mod:`.interim` — :class:`InterimPass`, the take so far transcribed at each short pause, so a
  surface may end a take as soon as it is right; :class:`TranscriptionSpeed`, which speech
  models are fast enough to be asked.

No ``aqt`` import: the listener and the timer are handed in.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.pipelines.hands_free.interim import (
    FAST_TRANSCRIPTION_S,
    SHORT_PAUSE_MS,
    InterimPass,
    TranscriptionSpeed,
)
from omnia.core.intelligence.speech.listening.pipelines.hands_free.listen import (
    IDLE,
    LISTEN_GRACE_MS,
    LISTENING,
    SPEAKING,
    HandsFreePipeline,
    TurnHooks,
)
from omnia.core.intelligence.speech.listening.pipelines.hands_free.rearm import Rearm

__all__ = [
    "FAST_TRANSCRIPTION_S",
    "IDLE",
    "LISTENING",
    "LISTEN_GRACE_MS",
    "SHORT_PAUSE_MS",
    "SPEAKING",
    "HandsFreePipeline",
    "InterimPass",
    "Rearm",
    "TranscriptionSpeed",
    "TurnHooks",
]
