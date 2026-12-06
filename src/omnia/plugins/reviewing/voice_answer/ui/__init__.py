"""Voice Answer in the reviewer, as the learner sees it (pure).

* :mod:`.view` — :class:`VoiceView`, the card webview's scripts built from
  ``gui/voice_answer/web``, with the panel's headings (:data:`LABELS`) and the button's phases.
* :mod:`.record_button` — the 🎤 button, wherever it is drawn: :class:`RecordButton`, in a
  corner of the card (:class:`CardRecordButton`) or in Anki's bottom bar
  (:class:`BarRecordButton`).
* :mod:`.pronunciation_view` — :class:`PronunciationView`, the Pronunciation check's button and
  panel in the card.
* :mod:`.check_button` — :class:`CheckBarButton`, the 🗣 in Anki's bottom bar that opens the
  check from anywhere on the card.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.ui.check_button import CheckBarButton
from omnia.plugins.reviewing.voice_answer.ui.record_button import (
    ICON,
    BarRecordButton,
    ButtonState,
    CardRecordButton,
    RecordButton,
)
from omnia.plugins.reviewing.voice_answer.ui.view import (
    CSS,
    DEFAULT_CORNER,
    ERROR,
    IDLE,
    LABELS,
    LISTENING,
    NO_ANSWER,
    RECORDING,
    TRANSCRIBING,
    WAITING,
    VoiceView,
)

__all__ = [
    "CSS",
    "DEFAULT_CORNER",
    "ERROR",
    "ICON",
    "IDLE",
    "LABELS",
    "LISTENING",
    "NO_ANSWER",
    "RECORDING",
    "TRANSCRIBING",
    "WAITING",
    "BarRecordButton",
    "ButtonState",
    "CardRecordButton",
    "CheckBarButton",
    "RecordButton",
    "VoiceView",
]
