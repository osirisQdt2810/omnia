"""The Speech recognition playground's controllers.

- ``speech_test``: :class:`SpeechTestController`, the ``stt_*`` ops: a take recorded or picked,
  transcribed word by word, and compared with another model.
- ``speech_check``: :class:`SpeechCheck`, the take checked against the Expected text: the
  reviewer's Pronunciation check, on this page.
"""

from __future__ import annotations

from omnia.gui.intelligence.settings.controllers.speech.speech_check import SpeechCheck
from omnia.gui.intelligence.settings.controllers.speech.speech_test import (
    SpeechTestController,
)

__all__ = ["SpeechCheck", "SpeechTestController"]
