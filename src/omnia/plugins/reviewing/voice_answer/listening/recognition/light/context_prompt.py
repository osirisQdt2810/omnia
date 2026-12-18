"""Light: the card's context with the answer masked is the prompt (:class:`ContextHint`, pure).

What the learner reads to recall the answer (its definition and example, an interviewer's
question) is plain preceding text Whisper leans on without being told the answer: "To jump
forward suddenly to attack someone, after waiting. The cat … on the mouse.". A card with no
context left (no Context field, or every word of it the answer) is heard as Off, and the panel
says why.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    MAX_PROMPT_CHARS,
    HintPrompt,
    RecognitionHint,
    fit,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.light.masking import (
    AnswerMask,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.registry import (
    register_hint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import LIGHT

#: Said in the panel when the card gave no context.
NO_CONTEXT = Text(
    "Hint strength Light: this card has no context to hint with (pick its Context fields), "
    "so it was heard without a hint.",
    "Mức gợi ý Nhẹ: thẻ này không có ngữ cảnh để gợi ý (hãy chọn Field ngữ cảnh của nó), nên "
    "nó được nghe không có gợi ý.",
)


@register_hint
class ContextHint(RecognitionHint):
    """The speech model is told the card's context, never its answer."""

    strength = LIGHT
    label = Text("Light", "Nhẹ")

    def prompt(self) -> HintPrompt:
        mask = AnswerMask((*self.card.answers, *self.card.key_phrases))
        context = self.card.context
        if not context.strip() or mask.hides_all(context):
            return HintPrompt(note=NO_CONTEXT)
        return HintPrompt(fit(mask.mask(context), MAX_PROMPT_CHARS))
