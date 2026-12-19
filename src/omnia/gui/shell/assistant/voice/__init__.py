"""The composer's voice input: one spoken question into the question box (STT only).

* :mod:`.composer_mic` — :class:`ComposerMic`, one spoken turn for the composer, live or whole.
* :mod:`.live_transcription` — :class:`LiveTranscription`, whether the next question is
  transcribed live and why not (:class:`LiveDecision`, ADR-120).
"""

from __future__ import annotations

from omnia.gui.shell.assistant.voice.composer_mic import ComposerMic
from omnia.gui.shell.assistant.voice.live_transcription import (
    LiveDecision,
    LiveTranscription,
)

__all__ = ["ComposerMic", "LiveDecision", "LiveTranscription"]
