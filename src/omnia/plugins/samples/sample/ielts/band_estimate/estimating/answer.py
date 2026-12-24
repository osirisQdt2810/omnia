"""What the learner wrote or said in an exam, with its task: :class:`ExamAnswer` (pure).

Also says when an answer is not worth a request (:meth:`ExamAnswer.refusal`): too little text
gives a misleading band, and too much is refused rather than cut without a word.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from omnia.core.language.i18n import Text

#: Under this share of the words the task asks for, a written answer is not estimated.
MIN_SHARE = 0.5
#: Under this many words heard, a spoken test is not estimated.
MIN_HEARD = 80
#: The longest answer sent, in characters.
MAX_CHARS = 20_000
#: The card's own rule (``W.count``): a word stands between spaces and holds a letter or digit.
_WORD = re.compile(r"[0-9A-Za-zÀ-ɏ]")


@dataclass(frozen=True)
class SpokenTurn:
    """One question of a spoken test and what was heard for it (``""``: nothing)."""

    index: int
    part: int
    question: str
    text: str


@dataclass(frozen=True)
class ExamAnswer:
    """One sitting's answer.

    Attributes:
        text: The learner's own words (a spoken test's answers, joined).
        prompt: The task (Writing).
        reference: The note's model answer (Writing), ``""`` for none.
        rubric: The note's own rubric, ``""`` for none.
        least: The fewest words the task asks for; 0 for a spoken test.
        turns: A spoken test's questions with what was heard, in order.
    """

    text: str
    prompt: str
    reference: str
    rubric: str
    least: int
    turns: tuple[SpokenTurn, ...] = ()

    @classmethod
    def spoken(cls, turns: tuple[SpokenTurn, ...], rubric: str) -> ExamAnswer:
        """A spoken test's answer: what was heard for each question asked."""
        heard = "\n".join(turn.text for turn in turns if turn.text)
        return cls(heard, "", "", rubric, 0, turns)

    @property
    def words(self) -> int:
        """How many words it holds, counted as the card counts them."""
        return sum(1 for word in self.text.split() if _WORD.search(word))

    def refusal(self) -> Optional[Text]:
        """Why no request is sent for it, or None."""
        if not self.words:
            if self.least:
                return Text(
                    "Nothing was written, so there is nothing to estimate.",
                    "Bạn chưa viết gì nên không có gì để ước lượng.",
                )
            return Text(
                "Nothing was heard, so there is nothing to estimate.",
                "Không nghe thấy gì nên không có gì để ước lượng.",
            )
        least = self.least * MIN_SHARE if self.least else MIN_HEARD
        if self.words < least:
            return Text(
                "Too short to estimate: {words} words, at least {least} needed.",
                "Quá ngắn để ước lượng: {words} từ, cần ít nhất {least}.",
            ).format(words=self.words, least=int(least + 0.5))
        if len(self.text) > MAX_CHARS:
            return Text(
                "Too long to estimate: over {most} characters.",
                "Quá dài để ước lượng: hơn {most} ký tự.",
            ).format(most=f"{MAX_CHARS:,}")
        return None

    def shortfall(self) -> Optional[Text]:
        """What the estimate says of an answer under its task's length, or None."""
        if not self.least or self.words >= self.least:
            return None
        return Text(
            "Under length: {words} of {least} words. The test takes marks off for this.",
            "Thiếu từ: {words} trên {least} từ. Bài thi trừ điểm lỗi này.",
        ).format(words=self.words, least=self.least)
