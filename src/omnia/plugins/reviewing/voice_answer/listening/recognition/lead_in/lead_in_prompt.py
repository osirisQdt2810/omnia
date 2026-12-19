"""Lead-in: an example sentence cut right before the answer is the prompt (:class:`LeadInHint`,
pure).

Whisper reads a prompt as the text spoken just before the audio, so a sentence that ends where
the answer starts primes it without naming the answer: told "The cat was hiding in the bushes,
ready to", whisper-large-v3 heard a learner's "pounce" as "pounce." where every other level
heard "Pounds.". The candidates are the card's Lead-in fields (:class:`~.lead_in_fields
.LeadInFields`), tried in order; the first that holds the answer with words before it is cut
there (:class:`~.cutting.LeadInCut`). A sentence answer follows its question, so a candidate that
does not hold it (the interviewer's question) is the lead-in whole.

When no candidate gives a lead-in, the take is heard as Light (the card's context, the answer
masked), and the panel says why; with no context for Light either, it is heard as Off.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    MAX_PROMPT_CHARS,
    HintPrompt,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.lead_in.cutting import (
    LeadInCut,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.light import (
    ContextHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.registry import (
    register_hint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import LEAD_IN

#: Said in the panel when no Lead-in field gave a lead-in, and Light ran instead.
AS_LIGHT = Text(
    "Bias recognition Lead-in: no Lead-in field has a sentence with words before the answer, so "
    "it was heard at Light.",
    "Nghiêng nhận dạng Câu dẫn: không Field câu dẫn nào có câu chứa đáp án với chữ đứng trước nó, nên "
    "nó được nghe ở mức Nhẹ.",
)
#: Said in the panel when neither a lead-in nor Light's context could be given.
AS_OFF = Text(
    "Bias recognition Lead-in: no Lead-in field has a sentence with words before the answer, and "
    "the card has no context for Light, so it was heard without a hint.",
    "Nghiêng nhận dạng Câu dẫn: không Field câu dẫn nào có câu chứa đáp án với chữ đứng trước nó, và "
    "thẻ không có ngữ cảnh cho mức Nhẹ, nên nó được nghe không có gợi ý.",
)
#: What Lead-in lacks on a card with no Lead-in field to read.
MISSING_LEAD_IN = Text(
    "Missing: Lead-in fields. This card has no Example, Sentence or Context field with text "
    "(Prompt or Question for a sentence answer); pick its Lead-in fields under Note types / "
    "cards.",
    "Thiếu: Field câu dẫn. Thẻ này không có field Example, Sentence hay Context nào có nội "
    "dung (Prompt hay Question với đáp án là câu); hãy chọn Field câu dẫn của nó ở Note type "
    "/ thẻ.",
)


@register_hint
class LeadInHint(RecognitionHint):
    """The speech model is told the words spoken just before the answer, never the answer."""

    strength = LEAD_IN
    label = Text("Lead-in", "Câu dẫn")

    def lacks(self) -> Optional[Text]:
        return None if self.card.lead_ins else MISSING_LEAD_IN

    def prompt(self) -> HintPrompt:
        lead_in = self.lead_in()
        if lead_in:
            return HintPrompt(LeadInCut.tail(lead_in, MAX_PROMPT_CHARS))
        light = ContextHint(self.card, self.aids).prompt()
        if light.text:
            return HintPrompt(light.text, AS_LIGHT)
        return HintPrompt(note=AS_OFF)

    def lead_in(self) -> str:
        """The first candidate cut right before the answer (a sentence answer's: whole when
        it does not hold the answer); ``""``: none gives one."""
        cut = LeadInCut(self.card.answers)
        for text in self.card.lead_ins:
            before = cut.before(text)
            if before is None and self.card.sentence:
                before = text
            if before:
                return before
        return ""
