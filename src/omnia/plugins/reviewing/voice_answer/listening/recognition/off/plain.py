"""Off: no prompt, nothing checked after hearing (:class:`NoHint`, pure).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    HintPrompt,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.registry import (
    register_hint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import OFF


@register_hint
class NoHint(RecognitionHint):
    """The model writes what it hears, with no prompt."""

    strength = OFF
    label = Text("Off", "Tắt")

    def prompt(self) -> HintPrompt:
        return HintPrompt()
