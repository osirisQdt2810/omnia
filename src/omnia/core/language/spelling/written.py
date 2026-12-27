"""Every way of writing one English word that counts as it (:class:`WrittenWord`, pure).

Not counted: capitals, marks around a word, apostrophes, hyphens, accents. The same word: a short
form and what it stands for ("he's", "he is", "he has"), a number under a hundred and its name, the
British and the American spelling, one word or two ("lamppost", "lamp post"). A form is kept without
its spaces, so the last needs no rule of its own; "its" therefore passes for "it's".
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator, Mapping
from functools import lru_cache
from types import MappingProxyType
from typing import ClassVar

from omnia.core.language.spelling.american import american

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


class WrittenWord:
    """The forms of a word."""

    #: Words written short, and in full.
    SHORT: ClassVar[Mapping[str, str]] = MappingProxyType(
        {
            "can't": "can not",
            "dr": "doctor",
            "gonna": "going to",
            "gotta": "got to",
            "let's": "let us",
            "mr": "mister",
            "ok": "okay",
            "shan't": "shall not",
            "wanna": "want to",
            "won't": "will not",
        }
    )
    #: Endings written short, and every word each stands for.
    ENDINGS: ClassVar[Mapping[str, tuple[str, ...]]] = MappingProxyType(
        {
            "n't": ("not",),
            "'re": ("are",),
            "'ve": ("have",),
            "'ll": ("will",),
            "'m": ("am",),
            "'d": ("would", "had"),
            "'s": ("is", "has"),
        }
    )
    _QUOTES: ClassVar[re.Pattern[str]] = re.compile("[\u2018\u2019\u02bc`]")
    _EDGES: ClassVar[re.Pattern[str]] = re.compile(r"^[^a-z0-9]+|[^a-z0-9]+$")
    _BETWEEN: ClassVar[re.Pattern[str]] = re.compile(r"[^a-z0-9']+")

    @classmethod
    def forms(cls, word: str) -> frozenset[str]:
        """Every form of ``word``, without spaces; none for a mark, which nobody says."""
        return _forms(word)

    @classmethod
    def same(cls, asked: str, given: str) -> bool:
        """Whether ``given`` is a way of writing ``asked``."""
        return bool(cls.forms(asked) & cls.forms(given))

    @classmethod
    def _tidy(cls, word: str) -> str:
        plain = "".join(
            c
            for c in unicodedata.normalize("NFD", word)
            if not unicodedata.combining(c)
        )
        return cls._EDGES.sub("", cls._QUOTES.sub("'", plain.lower()))

    @classmethod
    def _joined(cls, text: str) -> str:
        """``text`` in one spelling, its parts run together."""
        return "".join(
            american(cls._name(part).replace("'", ""))
            for part in cls._BETWEEN.split(text)
            if part
        )

    @staticmethod
    def _name(part: str) -> str:
        if not re.fullmatch(r"[0-9]{1,2}", part):
            return part
        tens, ones = divmod(int(part), 10)
        if tens < 2:
            return _ONES[int(part)]
        return _TENS[tens] + (_ONES[ones] if ones else "")

    @classmethod
    def _each(cls, word: str) -> Iterator[str]:
        bare = cls._tidy(word)
        yield cls._joined(bare)
        if bare in cls.SHORT:
            yield cls._joined(cls.SHORT[bare])
            return
        for ending, stands_for in cls.ENDINGS.items():
            if bare.endswith(ending) and len(bare) > len(ending):
                stem = cls._joined(bare[: -len(ending)])
                yield from (stem + full for full in stands_for)
                return


@lru_cache(maxsize=4096)
def _forms(word: str) -> frozenset[str]:
    return frozenset(form for form in WrittenWord._each(word) if form)
