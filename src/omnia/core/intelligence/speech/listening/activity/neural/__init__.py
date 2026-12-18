"""Neural noise handling: a voice-activity model on the learner's endpoint (pure until it sends).

:class:`ModelGate` asks a voice-activity model (:class:`VadClient`) whether the loud frames are
speech, in model windows (:class:`VadWindows`). Unavailable while omnia-infer serves no such
model: the setting greys Neural with the reason, and a listen asking for it listens as Standard.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity.neural.client import (
    NOT_SERVED,
    VadClient,
)
from omnia.core.intelligence.speech.listening.activity.neural.model_gate import (
    BATCH_WINDOWS,
    ModelGate,
)
from omnia.core.intelligence.speech.listening.activity.neural.windowing import (
    MODEL_RATE,
    WINDOW_SAMPLES,
    VadWindows,
)

__all__ = [
    "BATCH_WINDOWS",
    "MODEL_RATE",
    "NOT_SERVED",
    "WINDOW_SAMPLES",
    "ModelGate",
    "VadClient",
    "VadWindows",
]
