"""The words of a transcript or an answer, as units a comparison can line up (pure).

A speech model writes prose ("Well, it's 2 o'clock."), an answer field holds text the way a card
shows it, and the learner said neither: comparing them word for word needs one shape for both.
:class:`SpokenWords` cuts text into :class:`Token` objects whose ``key`` ignores case and
punctuation, keeps apostrophes inside a word ("it's"), splits hyphenated words ("well-known" is
two words, as it is said), and treats a number said in words as the same word as its digits
("two" and "2").
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.core.intelligence.providers.stt.contract import TimedWord
from omnia.core.reviewer.voice_input import SpokenNumber

#: A number written in digits (with its decimal or grouping marks), or a word with the
#: apostrophes inside it. Everything between two matches is punctuation or space.
_TOKEN = re.compile(r"\d+(?:[.,:]\d+)*|[^\W_]+(?:['’][^\W_]+)*")


@dataclass(frozen=True)
class Token:
    """One word, as shown and as compared.

    Attributes:
        text: The word as written (case kept, punctuation around it dropped).
        key: What it is compared by: case-folded, with one kind of apostrophe.
        source: Which word of the source it came from: the index of a transcript's word (two
            tokens share one when a word is hyphenated), or the token's own position in text.
        probability: The model's probability for the source word, when it gave one.
    """

    text: str
    key: str
    source: int
    probability: Optional[float] = None


class SpokenWords:
    """Cuts text and transcripts into tokens, and says when two tokens are the same word.

    Args:
        language: The language they are in (``"vi"`` reads a comma as a decimal mark).
    """

    def __init__(self, language: str = "") -> None:
        self._numbers = SpokenNumber(language)

    def of_text(self, text: str) -> list[Token]:
        """The tokens of plain ``text``; each one's ``source`` is its own position."""
        return [
            Token(match, _key(match), index)
            for index, match in enumerate(_TOKEN.findall(text or ""))
        ]

    def of_words(self, words: Sequence[TimedWord]) -> list[Token]:
        """The tokens of a transcript's words, each carrying its word's index and probability."""
        return [
            Token(match, _key(match), index, word.probability)
            for index, word in enumerate(words)
            for match in _TOKEN.findall(word.text)
        ]

    def same(self, first: Token, second: Token) -> bool:
        """Whether two tokens are the same word: equal keys, or the same number.

        One word against one word: a number said in several words ("twenty five") against one
        written in digits ("25") lines up as a substitution and an extra word.
        """
        if first.key == second.key:
            return True
        number = self._numbers.parse(first.key)
        return number is not None and number == self._numbers.parse(second.key)


def _key(word: str) -> str:
    return word.casefold().replace("’", "'")
