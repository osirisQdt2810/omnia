"""Which item of a list was meant, said aloud: "two", "B", "the second", "câu ba" (pure).

A list on a card numbers its items (1, 2, 3 …) or letters them (A, B, C …). A learner points at
one by saying its number, its letter or its ordinal, in English or Vietnamese, often with a word
in front: "number two", "option B", "the second one", "câu hai", "đáp án B", "thứ ba".
:class:`SpokenPosition` reads those, one position per word, and nothing else.

A recogniser writes what it heard, not what was meant: a lone "two" said loudly comes back as
"to" (the clipped recording sounds like the word, not the number), "uh, two" keeps its "uh",
and a short take often ends in a "Thank you." nobody said. Those are read too: hesitations
(:data:`FILLERS`) and a closing sign-off are dropped like lead-in words, and a word that sounds
like a number (:data:`_SOUNDS_LIKE`) counts as it where it cannot be anything else: heard alone,
or in an order, where every word must be a position.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Optional

from omnia.core.reviewer.voice_input.spoken.number import SpokenNumber

#: Hesitations: said around a position, never part of it. Kept apart from :data:`LEAD_IN`,
#: which the near match also drops from what was said: only the position readers drop these.
FILLERS = frozenset({"uh", "um", "uhm", "ah", "er", "erm", "hmm", "mm", "ờ", "ừm"})
#: What a recogniser adds to the end of a short take that nobody said ("Two. Thank you.").
_SIGN_OFFS = (("thank", "you"), ("thanks",), ("bye",))
#: Words said before (or after) a position that do not change it.
LEAD_IN = frozenset(
    {
        # English
        "number",
        "no",
        "option",
        "answer",
        "choice",
        "letter",
        "line",
        "step",
        "the",
        "it",
        "its",
        "it's",
        "is",
        "i",
        "think",
        "pick",
        "choose",
        "say",
        "one's",
        # Vietnamese
        "câu",
        "đáp",
        "án",
        "số",
        "phương",
        "chọn",
        "là",
        "cái",
        "dòng",
        "bước",
        "ý",
        "lựa",
        "tôi",
        "em",
        "nghĩ",
        "nghi",
    }
)
#: Ordinals, by position (``thứ`` + a digit word is read as an ordinal too).
_ORDINALS = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
    "ninth": 9,
    "tenth": 10,
    "1st": 1,
    "2nd": 2,
    "3rd": 3,
    "4th": 4,
    "5th": 5,
    "6th": 6,
    "nhất": 1,
    "nhat": 1,
}
_ORDINAL_PREFIX = {"thứ", "thu"}
#: What a recogniser writes for a number word heard alone, by the position it stands for:
#: read only where it cannot be an ordinary word (see :meth:`SpokenPosition.of_word`).
_SOUNDS_LIKE = {"won": 1, "to": 2, "too": 2, "for": 4}
#: Letters as a recogniser may spell them, by the letter.
_LETTER_NAMES = {
    "ay": "a",
    "bee": "b",
    "be": "b",
    "bê": "b",
    "bờ": "b",
    "see": "c",
    "sea": "c",
    "cee": "c",
    "xê": "c",
    "cờ": "c",
    "dee": "d",
    "đê": "d",
    "dê": "d",
    "dờ": "d",
    "ee": "e",
    "ef": "f",
    "eff": "f",
    "gee": "g",
}
_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?", re.UNICODE)


def words_of(text: str) -> list[str]:
    """``text`` as lower-case words (NFC, punctuation dropped): the unit every reader uses."""
    return _WORD.findall(unicodedata.normalize("NFC", text).casefold())


def is_sign_off(text: str) -> bool:
    """Whether ``text`` is only a closing sign-off ("Thank you."), which a speech model also
    writes for a take of silence or noise."""
    return tuple(words_of(text)) in _SIGN_OFFS


class SpokenPosition:
    """Reads a 1-based position from a word (or two) said about a list.

    Args:
        language: The answer's language, for the digits (see :class:`SpokenNumber`).
    """

    def __init__(self, language: str = "") -> None:
        self._numbers = SpokenNumber(language)

    @staticmethod
    def position_words(text: str) -> list[str]:
        """``text``'s words that can name positions: a closing sign-off, the lead-in words and
        the hesitations dropped."""
        words = words_of(text)
        for sign_off in _SIGN_OFFS:
            if (
                len(words) > len(sign_off)
                and tuple(words[-len(sign_off) :]) == sign_off
            ):
                words = words[: -len(sign_off)]
                break
        return [word for word in words if word not in LEAD_IN and word not in FILLERS]

    def of_word(
        self,
        word: str,
        count: int,
        *,
        letters: bool = True,
        sound_alikes: bool = False,
    ) -> Optional[int]:
        """The position one word names (``"two"``, ``"b"``, ``"second"``), or None.

        ``0`` for zero (on a card, "0 = I don't know"); a position past ``count`` is None.
        ``sound_alikes``: ``"to"`` is 2 too, as a recogniser writes a "two" heard alone; only
        where the word cannot be an ordinary one ("It's for you" names no position).
        """
        position: Optional[int] = _ORDINALS.get(word)
        if position is None and sound_alikes:
            position = _SOUNDS_LIKE.get(word)
        if position is None and letters:
            letter = _LETTER_NAMES.get(word, word)
            if len(letter) == 1 and "a" <= letter <= "z":
                position = ord(letter) - ord("a") + 1
        if position is None:
            value = self._numbers.parse(word)
            if value is not None and value == int(value) and value >= 0:
                position = int(value)
        if position is None or position > count:
            return None
        return position

    def of_phrase(self, text: str, count: int) -> Optional[int]:
        """The one position a short phrase names (``"number two"``, ``"thứ ba"``), or None.

        Every other word must be a lead-in word; two positions (``"two or three"``) are none.
        """
        found: Optional[int] = None
        words = self.position_words(text)
        if words and words[-1] in ("one", "cái"):
            words = words[:-1] or words  # "the second one"; "one" alone stays one
        alone = len(words) == 1
        at = 0
        while at < len(words):
            word = words[at]
            if word in _ORDINAL_PREFIX and at + 1 < len(words):
                word, at = words[at + 1], at + 1  # "thứ hai" = the second
            position = self.of_word(word, count, sound_alikes=alone)
            if position is None or found is not None:
                return None
            found, at = position, at + 1
        return found
