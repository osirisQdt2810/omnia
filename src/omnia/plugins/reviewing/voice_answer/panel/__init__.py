"""Voice Answer in the reviewer, as the learner sees it: the views and buttons in the card.

Modules:

- ``check_button``: The 🗣 in Anki's bottom bar: the Pronunciation check, from anywhere on the
  card (pure).
- ``meter_chip``: The live level meter in the 🎤's "Listening…" chip (pure).
- ``pronunciation_view``: The Pronunciation check's reviewer scripts, built from
  ``gui/reviewing/voice_answer/web`` (pure).
- ``record_button``: The 🎤 button, wherever it is drawn (pure).
- ``view``: Voice Answer's card webview scripts, built from ``gui/reviewing/voice_answer/web`` (pure).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.reviewing.voice_answer.panel.check_button import CheckBarButton
from omnia.plugins.reviewing.voice_answer.panel.meter_chip import MeterChip
from omnia.plugins.reviewing.voice_answer.panel.pronunciation_view import (
    PronunciationView,
)
from omnia.plugins.reviewing.voice_answer.panel.record_button import (
    BarRecordButton,
    CardRecordButton,
    RecordButton,
)
from omnia.plugins.reviewing.voice_answer.panel.view import DEFAULT_CORNER, VoiceView

__all__ = [
    "DEFAULT_CORNER",
    "BarRecordButton",
    "CardRecordButton",
    "CheckBarButton",
    "MeterChip",
    "PronunciationView",
    "RecordButton",
    "VoiceView",
]
