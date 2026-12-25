"""Word list: the answer hidden among common words, then the Acoustic check (:class:`WordListHint`,
pure).

The prompt is ``done, <answer>, <word>, <word>, <word>.``: the model hears the take knowing the
answer is a word that may come, among others that may as well, so the learner's own sounds decide
more than with the answer alone. The answer stands second and the others come from
:class:`~.distractors.Distractors`, the shape it was measured in (ADR-150). What comes back is
weighed by the Acoustic check like a take heard untold.

The prompt holds the answer, so two guards stand before the check. A transcript with another word
of the list is the list written back (:class:`~..echo.ListEcho`): it is thrown away and the take
heard again without the prompt. One that names the answer is kept only when somebody spoke
(:class:`~.guarded.GuardedCheck`); else the take comes back with no words.

An answer of several words, one in another language, or answers too long for a prompt send no
prompt: the take is heard as the Acoustic check, and the panel says why. So is, without a line,
one heard by a model that reads no prompt.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

from omnia.core.intelligence.providers.stt.provider import STTProvider
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.distractors import (
    Distractors,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.guarded import (
    GuardedCheck,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.items import (
    ItemsHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.echo import (
    ListEcho,
    PromptEcho,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    MAX_PROMPT_CHARS,
    Hearing,
    HintCard,
    HintPrompt,
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.registry import (
    register_hint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    WORD_LIST,
)

#: The word the list starts with.
LEAD = "done"
#: How many common words follow the answer.
OTHERS = 3

NOT_ONE_WORD = Text(
    "Bias recognition Word list: this answer is not one word, so it was heard as the Acoustic "
    "check.",
    "Nghiêng nhận dạng Danh sách từ: đáp án này không phải một từ, nên nó được nghe như Kiểm "
    "tra âm học.",
)
NOT_ENGLISH = Text(
    "Bias recognition Word list: its words are English only, so this answer was heard as the "
    "Acoustic check.",
    "Nghiêng nhận dạng Danh sách từ: các từ của nó chỉ có tiếng Anh, nên đáp án này được nghe "
    "như Kiểm tra âm học.",
)
TOO_LONG = Text(
    "Bias recognition Word list: the answers are too long for a list, so they were heard as "
    "the Acoustic check.",
    "Nghiêng nhận dạng Danh sách từ: các đáp án quá dài cho một danh sách, nên chúng được nghe "
    "như Kiểm tra âm học.",
)
MISSING_ONE_WORD = Text(
    "Missing: a one-word answer. Word list hides a single word, not a phrase or a sentence.",
    "Thiếu: đáp án một từ. Danh sách từ chỉ giấu một từ, không giấu cụm từ hay câu.",
)
MISSING_ENGLISH = Text(
    "Missing: an English answer. Word list's words are English only (Language).",
    "Thiếu: đáp án tiếng Anh. Các từ của Danh sách từ chỉ có tiếng Anh (Ngôn ngữ).",
)
#: Why the prompt was not sent, then what the Acoustic check made of the take.
_BOTH = Text("{why} {check}", "{why} {check}")  # i18n: keep


@register_hint
class WordListHint(GuardedCheck):
    """The speech model is told the answer among common words; the take is then weighed."""

    strength = WORD_LIST
    label = Text("Word list", "Danh sách từ")

    def lacks(self) -> Optional[Text]:
        if not self._one_word:
            return MISSING_ONE_WORD
        if not self._english:
            return MISSING_ENGLISH
        return super().lacks()

    def prompt(self) -> HintPrompt:
        answers = self.card.answers
        if not answers:
            return HintPrompt()
        if not self._one_word:
            return HintPrompt(note=NOT_ONE_WORD)
        if not self._english:
            return HintPrompt(note=NOT_ENGLISH)
        others = Distractors().beside((LEAD, *answers), OTHERS)
        listed = list(dict.fromkeys((LEAD, *answers, *others)))
        text = ", ".join(listed) + "."
        if len(text) > MAX_PROMPT_CHARS:
            return HintPrompt(note=TOO_LONG)
        return HintPrompt(text)

    def echo(self, prompt: str) -> PromptEcho:
        return ListEcho(prompt, self.card.answers)

    def for_items(self, card: HintCard) -> RecognitionHint:
        read = replace(self.card, expected=card.expected, language=card.language)
        return ItemsHint(read, self.aids)

    def checked(
        self, hearing: Hearing, stt: STTProvider, audio: bytes, language: str
    ) -> Hearing:
        weighed = super().checked(hearing, stt, audio, language)
        note = weighed.note or hearing.note
        if weighed.note is not None and hearing.note is not None:
            note = _BOTH.format(why=hearing.note, check=weighed.note)
        return replace(weighed, prompt=hearing.prompt, note=note, told=hearing.told)

    @property
    def _one_word(self) -> bool:
        return all(len(answer.split()) == 1 for answer in self.card.answers)

    @property
    def _english(self) -> bool:
        return (self.card.language or "en").lower().startswith("en")
