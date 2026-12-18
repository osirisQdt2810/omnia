"""Full: the expected answer as written is the prompt (:class:`AnswerHint`, pure).

A word is sent as ``pounce.``; a sentence whole, cut at a word inside the prompt's limit;
several accepted answers (a Memory Stages Level-2 question) together, ``leap, spring.``.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    HintPrompt,
    RecognitionHint,
    answer_prompt,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.registry import (
    register_hint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import FULL


@register_hint
class AnswerHint(RecognitionHint):
    """The speech model is told the expected answer before it hears the take."""

    strength = FULL
    label = Text("Full", "Đầy đủ")

    def prompt(self) -> HintPrompt:
        return HintPrompt(answer_prompt(self.card.answers))
