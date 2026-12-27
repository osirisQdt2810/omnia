"""How a film's line is said, word by word (:class:`SpokenIpa`). Pure: no model, no network.

Each word's American pronunciation from the dictionary shipped with Omnia. The little words are
written the way they are said inside a sentence (*to* /tə/, *and* /ənd/), and in full where they
end it ("What are you looking **at**?"). An actor may say any word another way: this is what a
dictionary prints, not what was heard.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from types import MappingProxyType
from typing import ClassVar

from omnia.core.intelligence.speech.pronunciation.dictionary import (
    PronouncingDictionary,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import (
    FilmLine,
    IpaRows,
)

_ONES = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
_TENS = [
    "-",
    "-",
    "twenty",
    "thirty",
    "forty",
    "fifty",
    "sixty",
    "seventy",
    "eighty",
    "ninety",
]


class SpokenIpa:
    """Writes the IPA of a line.

    Args:
        dictionary: Looks a word up.
    """

    #: The little words, as they are said before another word.
    _WEAK: ClassVar[Mapping[str, str]] = MappingProxyType(
        {
            "a": "ə",
            "am": "əm",
            "an": "ən",
            "and": "ənd",
            "as": "əz",
            "at": "ət",
            "but": "bət",
            "can": "kən",
            "for": "fɚ",
            "from": "frəm",
            "of": "əv",
            "than": "ðən",
            "that": "ðət",
            "the": "ðə",
            "them": "ðəm",
            "to": "tə",
            "us": "əs",
            "was": "wəz",
            "were": "wɚ",
        }
    )
    #: Words whose first entry is not the one a learner's dictionary prints.
    _PRINTED: ClassVar[Mapping[str, str]] = MappingProxyType(
        {"thirty": "ˈθɝti", "every": "ˈɛvri", "our": "ˈaʊɚ"}
    )
    _VOWEL: ClassVar[re.Pattern[str]] = re.compile(r"[ˈ]?[aeiouæɑɔəɛɪʊʌɝɚ]")
    _PART: ClassVar[re.Pattern[str]] = re.compile(r"[a-z]+(?:'[a-z]+)*|\d+")
    _ENDS: ClassVar[re.Pattern[str]] = re.compile(r"[.?!;:,…][\"'”’)]*$")

    def __init__(self, dictionary: PronouncingDictionary | None = None) -> None:
        self._dictionary = dictionary or PronouncingDictionary()

    def field(self, lines: Iterable[FilmLine]) -> str:
        """The IPA field of ``lines`` (in the clip's time)."""
        return IpaRows.write((line, self.words(line.text)) for line in lines)

    @classmethod
    def weak(cls, word: str) -> bool:
        """Whether ``word`` is said shorter inside a sentence than by itself."""
        return cls._bare(word) in cls._WEAK

    def words(self, text: str) -> tuple[str, ...]:
        """How each word of ``text``, cut at spaces as the card cuts it, is said; ``""`` for one
        the dictionary does not list."""
        written = text.split()
        said = [self._word(word) for word in written]
        for i, word in enumerate(written[:-1]):
            weak = self._WEAK.get(self._bare(word))
            if weak and not self._ENDS.search(word):
                said[i] = weak
            # "the" before a vowel is /ði/.
            if weak == "ðə" and self._VOWEL.match(said[i + 1]):
                said[i] = "ði"
        return tuple(said)

    @staticmethod
    def _bare(word: str) -> str:
        return re.sub(r"[^a-z']", "", word.lower().replace("’", "'")).strip("'")

    def _word(self, word: str) -> str:
        """One written word: "Nora," or "twenty-one" or "20"; ``""`` when a part is not known."""
        parts = []
        for part in self._PART.findall(word.lower().replace("’", "'")):
            names = self._number(part) if part.isdigit() else [part]
            parts += [self._listed(name) for name in names] or [""]
        return "".join(parts) if parts and all(parts) else ""

    def _listed(self, word: str) -> str:
        listed = self._PRINTED.get(word) or self._dictionary.ipa(word)
        # "it's" is listed as "its", and a possessive under its word without the apostrophe.
        return listed or self._dictionary.ipa(word.replace("'", ""))

    @staticmethod
    def _number(digits: str) -> list[str]:
        """The words of a number under a hundred; none for a longer one, which is read in more
        than one way (a year, a room)."""
        value = int(digits)
        if value < 20:
            return [_ONES[value]]
        if value < 100:
            tens, ones = divmod(value, 10)
            return [_TENS[tens], *([_ONES[ones]] if ones else [])]
        return []
