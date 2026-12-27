"""What a key phrase must be, and one found by rule (:class:`PhraseRule`). Pure.

The words that carry a line: a verb with its object or place, a fixed pair. "The man is [[loading a
cart]]", never "is" or "a man" alone. A text model chooses better; the rule stands in for it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import ClassVar


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


class PhraseRule:
    """Checks, finds and marks phrases."""

    #: The most words of a phrase, and of the second one a long line gets.
    MOST: ClassVar[int] = 7
    MOST_SECOND: ClassVar[int] = 3
    #: From how many words on a line has a second phrase.
    LONG: ClassVar[int] = 9
    _BE: ClassVar[re.Pattern[str]] = re.compile(
        r"(?:\b(?:is|are|was|were|has|have|had)|(?<=\w)'(?:s|re|ve))\s+", re.I
    )
    _SMALL: ClassVar[frozenset[str]] = _words(
        "a an the is are was were be been being has have had he she it they we you i his her its "
        "their some one of in on at to by for from with and or not there that this very already "
        "man men woman women people person"
    )
    #: Words a phrase may not end on, and those it may be cut before.
    _LOOSE: ClassVar[frozenset[str]] = _words(
        "a an the his her its their some of to by for from with and or into onto"
    )
    _JOINS: ClassVar[frozenset[str]] = _words(
        "in on at by for from with near under over behind beside between along across into onto "
        "through next against to while and"
    )

    @classmethod
    def fits(cls, line: str, phrase: str, *, second: bool = False) -> bool:
        """Whether ``phrase`` may be the blank of ``line``: words of it, whole, few enough, not
        the whole line, and with something worth learning in it."""
        words = cls._bare(phrase).split()
        most = cls.MOST_SECOND if second else cls.MOST
        return (
            (1 if second else 2) <= len(words) <= most
            and len(words) < len(line.split())
            and cls._place(line, phrase) >= 0
            and any(word.lower() not in cls._SMALL for word in words)
        )

    @classmethod
    def mark(cls, line: str, phrases: Sequence[str]) -> str:
        """``line`` with ``[[`` and ``]]`` around each of ``phrases``; its stop stays outside."""
        for phrase in phrases:
            bare = cls._bare(phrase)
            at = cls._place(line, bare)
            if at >= 0:
                line = f"{line[:at]}[[{bare}]]{line[at + len(bare):]}"
        return line

    @classmethod
    def find(cls, line: str) -> tuple[str, ...]:
        """The phrase of ``line``, and the second one of a long line."""
        text = cls._bare(line)
        verb = cls._BE.search(text)
        rest = text[verb.end() :] if verb else ""
        plain = re.sub(r"^(?:(?:not|already|been|being)\s+)+", "", rest, flags=re.I)
        words = plain.split()
        if len(words) == 1:
            # "A [[lantern is being lit]]": "lit" alone says too little.
            whole = " ".join(cls._from_something(text.split()))
            passive = text[verb.start() :].lstrip("'") if verb else rest
            words = (whole if cls.fits(line, whole) else passive).split()
        if len(words) < 2:
            words = text.split()[-min(4, len(text.split()) - 1) :]
        first = " ".join(cls._shortened(words))
        if not cls.fits(line, first):
            return ()
        if len(line.split()) < cls.LONG:
            return (first,)
        return (first, *cls._subject(line, text[: verb.start()] if verb else "", first))

    @classmethod
    def _from_something(cls, words: list[str]) -> list[str]:
        """``words`` from the first one that is not a small one on."""
        while words and words[0].lower() in cls._SMALL:
            words = words[1:]
        return words

    @classmethod
    def _shortened(cls, words: list[str]) -> list[str]:
        """At most :data:`MOST` words, cut where a part of the sentence begins."""
        if len(words) > cls.MOST:
            cuts = [
                at for at in range(3, cls.MOST + 1) if words[at].lower() in cls._JOINS
            ]
            words = words[: cuts[-1] if cuts else cls.MOST]
        while len(words) > 2 and words[-1].lower() in cls._LOOSE:
            words = words[:-1]
        return words

    @classmethod
    def _subject(cls, line: str, before: str, first: str) -> tuple[str, ...]:
        """Who or what the line is about, when that says something."""
        subject = " ".join(cls._from_something(before.split()))
        apart = cls._place(line, subject) + len(subject) < cls._place(line, first)
        return (subject,) if cls.fits(line, subject, second=True) and apart else ()

    @staticmethod
    def _bare(text: str) -> str:
        return " ".join(text.split()).strip(' .,?!…;:"')

    @staticmethod
    def _place(line: str, phrase: str) -> int:
        """Where ``phrase`` stands in ``line`` as whole words, outside a marked phrase; -1: nowhere."""
        if not phrase:
            return -1
        for found in re.finditer(
            rf"(?<![\w'\-]){re.escape(phrase)}(?![\w'\-])", line, re.I
        ):
            before = line[: found.start()]
            if before.count("[[") == before.count("]]") and "[[" not in found.group():
                return found.start()
        return -1
