"""Dictation: a pressed spoken turn, ended on a pause, transcribed (the Assistant's composer).

* :mod:`.take` — :class:`DictationPipeline`, one turn from the press to its text, reported as
  :class:`TurnUpdate` s; press-to-talk where live listening cannot open.
* :mod:`.transcribe` — :class:`Transcription`, the recording → its text, off the main thread.

No ``aqt`` import: Anki's recorder and live input are reached lazily.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.pipelines.dictation.take import (
    IDLE,
    LISTENING,
    MAX_RECORDING_MS,
    RECORDING,
    STOP_WATCHDOG_MS,
    TRANSCRIBING,
    DictationPipeline,
    TurnUpdate,
)
from omnia.core.intelligence.speech.listening.pipelines.dictation.transcribe import (
    Transcription,
)

__all__ = [
    "IDLE",
    "LISTENING",
    "MAX_RECORDING_MS",
    "RECORDING",
    "STOP_WATCHDOG_MS",
    "TRANSCRIBING",
    "DictationPipeline",
    "Transcription",
    "TurnUpdate",
]
