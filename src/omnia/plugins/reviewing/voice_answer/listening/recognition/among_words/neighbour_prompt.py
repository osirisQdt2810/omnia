"""Sound-alikes: the answer shuffled among its neighbours is the prompt (:class:`SoundAlikeHint`,
pure).

Told "bounce, pounds, pounce, pounced.", Whisper hears the take among the words it could be
confused with, not toward the answer alone, so the learner's own sounds still decide. The
neighbours come from omnia-infer's table (CMUdict, ranked by closeness and frequency): English
words only. Only an answer of one word gets them; a phrase or a sentence, a language other than
English, a word the table does not hold, or no omnia-infer to ask is heard as Off, and the panel
says why. The shuffle is the same for the same word, so a card is always hinted alike.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import random
from typing import Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    HintPrompt,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.registry import (
    register_hint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    SOUND_ALIKES,
)

NOT_ONE_WORD = Text(
    "Bias recognition Sound-alikes: this answer is not one word, so it was heard without a hint.",
    "Nghiêng nhận dạng Từ nghe giống: đáp án này không phải một từ, nên nó được nghe không có gợi ý.",
)
NOT_ENGLISH = Text(
    "Bias recognition Sound-alikes: sound-alikes are English words only, so this answer was heard "
    "without a hint.",
    "Nghiêng nhận dạng Từ nghe giống: chỉ có từ nghe giống cho tiếng Anh, nên đáp án này được nghe "
    "không có gợi ý.",
)
NONE_KNOWN = Text(
    "Bias recognition Sound-alikes: no sound-alikes are known for “{word}”, so it was heard "
    "without a hint.",
    "Nghiêng nhận dạng Từ nghe giống: chưa biết từ nghe giống nào của “{word}”, nên nó được nghe "
    "không có gợi ý.",
)
NO_SOURCE = Text(
    "Bias recognition Sound-alikes: {reason} It was heard without a hint.",
    "Nghiêng nhận dạng Từ nghe giống: {reason} Nó được nghe không có gợi ý.",
)
_NO_INFER = Text(
    "no omnia-infer endpoint is set up to ask.",
    "chưa có endpoint omnia-infer nào để hỏi.",
)


#: What Sound-alikes lacks, by what is missing.
MISSING_ONE_WORD = Text(
    "Missing: a one-word answer. Sound-alikes hints a single word, not a phrase or a sentence.",
    "Thiếu: đáp án một từ. Từ nghe giống chỉ gợi ý một từ, không gợi ý cụm từ hay câu.",
)
MISSING_ENGLISH = Text(
    "Missing: an English answer. Sound-alikes are English words only (Language).",
    "Thiếu: đáp án tiếng Anh. Từ nghe giống chỉ có cho từ tiếng Anh (Ngôn ngữ).",
)
MISSING_INFER = Text(
    "Missing: omnia-infer. Sound-alikes come from an omnia-infer endpoint (AI settings → 🔑 "
    "Keys).",
    "Thiếu: omnia-infer. Từ nghe giống được lấy từ một endpoint omnia-infer (Cài đặt AI → 🔑 "
    "Key).",
)


@register_hint
class SoundAlikeHint(RecognitionHint):
    """The speech model is told the answer among the words that sound like it."""

    strength = SOUND_ALIKES
    label = Text("Sound-alikes", "Từ nghe giống")

    def lacks(self) -> Optional[Text]:
        answers = self.card.answers
        if len(answers) != 1 or len(answers[0].split()) != 1:
            return MISSING_ONE_WORD
        if not (self.card.language or "en").lower().startswith("en"):
            return MISSING_ENGLISH
        return MISSING_INFER if self.aids.sound_alikes is None else None

    def prompt(self) -> HintPrompt:
        answers = self.card.answers
        if len(answers) != 1 or len(answers[0].split()) != 1:
            return HintPrompt(note=NOT_ONE_WORD)
        word = answers[0]
        language = self.card.language or "en"
        if not language.lower().startswith("en"):
            return HintPrompt(note=NOT_ENGLISH)
        lookup = self.aids.sound_alikes
        if lookup is None:
            return HintPrompt(note=NO_SOURCE.format(reason=_NO_INFER))
        try:
            found = lookup(word, self.card.neighbours, language)
        except ProviderError as exc:
            return HintPrompt(note=NO_SOURCE.format(reason=str(exc)))
        others = [w for w in found if w.lower() != word.lower()][: self.card.neighbours]
        if not others:
            return HintPrompt(note=NONE_KNOWN.format(word=word))
        words = [word, *others]
        random.Random(word.lower()).shuffle(words)
        return HintPrompt(", ".join(words) + ".")
