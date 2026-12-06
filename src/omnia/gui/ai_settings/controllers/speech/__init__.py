"""The Speech recognition playground's controllers.

- ``speech_test``: :class:`SpeechTestController`, the ``stt_*`` ops: a take recorded or picked,
  transcribed word by word, and compared with another model.
"""

from __future__ import annotations

from omnia.gui.ai_settings.controllers.speech.speech_test import SpeechTestController

__all__ = ["SpeechTestController"]
