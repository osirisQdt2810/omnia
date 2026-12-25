"""AI noise handling: a voice-activity model on the learner's omnia-infer (ADR-149).

:class:`ModelGate` asks a voice-activity model whether each frame is speech, and judges as Robust
whenever the model cannot be asked. The model itself is a
:class:`~omnia.core.intelligence.providers.stt.voice_activity.SpeechDetector`, handed over by the
listen's :class:`~.speech_source.SpeechSource`, so nothing here knows of servers.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity.neural.model_gate import (
    ModelGate,
)
from omnia.core.intelligence.speech.listening.activity.neural.speech_source import (
    SpeechSource,
)

__all__ = ["ModelGate", "SpeechSource"]
