"""Robust noise handling: the sound's colour and steadiness as well as its level (pure).

:class:`VoiceScore` takes a frame for voice only when it is loud enough over a floor that keeps
learning the room, its spectrum is voice-like and its level moves; the learner's Voice
strictness (:class:`Strictness`, Low / Medium / High) sets how voice-like. No model, no network:
the spectrum is a small DFT per frame (:mod:`...features.spectrum`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity.robust.strictness import (
    STRICTNESS_LABELS,
    STRICTNESSES,
    Strictness,
)
from omnia.core.intelligence.speech.listening.activity.robust.voice_score import (
    SHAPE_FRAMES,
    VoiceScore,
)

__all__ = [
    "SHAPE_FRAMES",
    "STRICTNESSES",
    "STRICTNESS_LABELS",
    "Strictness",
    "VoiceScore",
]
