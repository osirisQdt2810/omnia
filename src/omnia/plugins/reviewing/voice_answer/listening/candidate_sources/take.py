"""The transcript every candidate is written from (:class:`HeardTake`, pure).

Candidates are written as the transcript is (its first capital, its end mark: "Pounds." is
scored beside "Pounce.", never "pounce"), since a model's own style shifts a score as much as a
sound does; a phrase put in keeps the end mark of the last word it replaces.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources.weighed import (
    Candidate,
)

_WORD = re.compile(r"\w+(?:['’]\w+)*")
#: The marks a transcript may end a word with.
END_MARKS = ".!?…,;:"


class HeardTake:
    """The transcript as heard, word by word.

    Args:
        heard: The transcript as the speech model wrote it.

    Attributes:
        text: The transcript, stripped.
        words: Its words as written (split on spaces).
        folded: Each of :attr:`words` as words only, lowercase.
        style: How it is written.
    """

    def __init__(self, heard: str) -> None:
        self.text = heard.strip()
        self.words = self.text.split()
        self.folded = tuple(fold(word) for word in self.words)
        self.style = TranscriptStyle.of(self.text)

    def says(self, phrase: str) -> bool:
        """Whether the transcript already says ``phrase`` (words only, any case)."""
        target = fold(phrase).split()
        return bool(target) and contains(fold(self.text).split(), target)

    def splice(
        self, phrase: str, span: tuple[int, int], *, aligned: bool = False
    ) -> Candidate:
        """The candidate putting ``phrase`` in place of the words ``span`` covers."""
        start, end = span
        words = list(self.words)
        words[start:end] = put_in(phrase, words[start:end])
        return Candidate(
            " ".join(words),
            phrase=phrase,
            span=span,
            target=phrase,
            replaced=" ".join(self.words[start:end]),
            aligned=aligned,
        )


@dataclass(frozen=True)
class TranscriptStyle:
    """How a transcript is written: a capital first letter, and its end mark."""

    capital: bool
    end: str

    @classmethod
    def of(cls, text: str) -> TranscriptStyle:
        first = next((ch for ch in text if ch.isalpha()), "")
        stripped = text.rstrip()
        end = stripped[len(stripped.rstrip(END_MARKS)) :]
        return cls(first.isupper(), end)

    def apply(self, answer: str) -> str:
        """``answer`` written as the transcript is."""
        text = " ".join(answer.split()).rstrip(END_MARKS)
        if self.capital and text:
            text = text[0].upper() + text[1:]
        return text + self.end


def fold(text: str) -> str:
    """``text`` as words only, lowercase."""
    return " ".join(_WORD.findall(text.lower().replace("’", "'")))


def contains(words: Sequence[str], target: Sequence[str]) -> bool:
    """Whether ``target`` is a run of ``words``."""
    n = len(target)
    return any(
        list(words[i : i + n]) == list(target) for i in range(len(words) - n + 1)
    )


def put_in(phrase: str, replaced: Sequence[str]) -> list[str]:
    """``phrase``'s words in place of ``replaced``, keeping the end mark of its last word."""
    words = phrase.split()
    last = replaced[-1] if replaced else ""
    end = last[len(last.rstrip(END_MARKS)) :]
    if words and end:
        words[-1] = words[-1].rstrip(END_MARKS) + end
    return words
