"""A long answer as the parts it is asked in: :class:`AnswerParts` and its :class:`Part`.

A note's Parts field, split by ``||``, gives the parts when it holds two or more. Without them,
an Answer longer than :data:`LONG_ANSWER_WORDS` words is cut into sentence groups of about
:data:`CHUNK_WORDS` words (the last group joins the one before when it is short). Anything else
is a short answer, asked whole as before. A note whose Format asks a gap or a pick (a cloze, a
number, a choice between written options) is never stepped.

The card template splits the same way (``IV.parts`` in Interview Speaking's Ask card), so a
card shows the same parts with Omnia and without it; with Omnia the reviewer hands the page the
parts it split here.

Each part carries its words (its weight in the card's score) and the key phrases of the note
that it says: a part is graded by the key phrases found in it.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from omnia.core.language.notes.text import strip_markup

#: An answer longer than this many words, without Parts, is stepped through in sentence groups.
LONG_ANSWER_WORDS = 40
#: A sentence group closes once it holds this many words.
CHUNK_WORDS = 25
#: A last group shorter than this joins the group before it.
MIN_LAST_WORDS = 10
#: Formats whose Answer is a gap filled or an option picked: asked whole, never stepped.
WHOLE_FORMATS = frozenset({"cloze", "number", "typed", "pick", "mc", "rqpick", "pron"})
#: Where a sentence ends: its stop (and a closing quote or bracket) before a space or the end,
#: so "3.5 ms" stays one sentence.
_STOP = re.compile(r"[.!?]+[\"'”’)\]]*(?=\s|$)")
_SPACES = re.compile(r"\s+")


def _words(text: str) -> int:
    return len(text.split())


def sentences(text: str) -> list[str]:
    """``text``'s sentences, in order (the card template cuts them the same way)."""
    found: list[str] = []
    start = 0
    for stop in _STOP.finditer(text):
        found.append(text[start : stop.end()].strip())
        start = stop.end()
    found.append(text[start:].strip())
    return [sentence for sentence in found if sentence]


def _plain(value: str) -> str:
    return _SPACES.sub(" ", strip_markup(value or "", keep_line_breaks=False)).strip()


@dataclass(frozen=True)
class Part:
    """One part of a long answer.

    Attributes:
        index: Its place, from 0.
        text: Its words, as plain text, with the connector that opens it.
        key_phrases: The note's key phrases this part says (graded by them).
    """

    index: int
    text: str
    key_phrases: tuple[str, ...] = ()

    @property
    def words(self) -> int:
        """How many words it has: its weight in the card's score (at least 1)."""
        return max(1, _words(self.text))

    @property
    def sentences(self) -> tuple[str, ...]:
        """Its sentences, in order (the whole text when it has no stop)."""
        return tuple(sentences(self.text)) or (self.text,)

    @property
    def first_sentence(self) -> str:
        """Its first sentence: what a choice between parts shows."""
        return self.sentences[0]


@dataclass(frozen=True)
class AnswerParts:
    """The parts a note's answer is asked in (none: a short answer, asked whole)."""

    parts: tuple[Part, ...] = ()

    @classmethod
    def of(
        cls,
        parts: str,
        answer: str,
        key_phrases: str = "",
        answer_format: str = "",
    ) -> AnswerParts:
        """The parts of a note, from its Parts, Answer, KeyPhrases and Format fields."""
        if answer_format.strip().lower() in WHOLE_FORMATS:
            return cls()
        texts = cls.split(parts)
        if len(texts) < 2:
            texts = cls.chunks(_plain(answer))
        if len(texts) < 2:
            return cls()
        phrases = cls.split(key_phrases)
        return cls(
            tuple(
                Part(index, text, cls._said_in(text, phrases))
                for index, text in enumerate(texts)
            )
        )

    @staticmethod
    def split(value: str) -> list[str]:
        """``value`` split by ``||``: each item as plain text, the blank ones dropped."""
        items = (_plain(item) for item in (value or "").split("||"))
        return [item for item in items if item]

    @staticmethod
    def chunks(answer: str) -> list[str]:
        """A long answer cut into sentence groups (none for one too short to step)."""
        if _words(answer) <= LONG_ANSWER_WORDS:
            return []
        groups: list[list[str]] = [[]]
        for sentence in sentences(answer):
            if sum(_words(s) for s in groups[-1]) >= CHUNK_WORDS:
                groups.append([])
            groups[-1].append(sentence)
        if len(groups) > 1 and sum(_words(s) for s in groups[-1]) < MIN_LAST_WORDS:
            groups[-2].extend(groups.pop())
        return [" ".join(group) for group in groups if group]

    @staticmethod
    def _said_in(text: str, phrases: Sequence[str]) -> tuple[str, ...]:
        """The key phrases ``text`` says, compared loosely (case and spacing)."""
        said = f" {_SPACES.sub(' ', text.casefold())} "
        return tuple(
            phrase
            for phrase in phrases
            if _SPACES.sub(" ", phrase.casefold()).strip() in said
        )

    @property
    def stepped(self) -> bool:
        """It is asked part by part (two parts or more)."""
        return len(self.parts) >= 2

    @property
    def weights(self) -> tuple[int, ...]:
        """Each part's weight in the card's score: its words."""
        return tuple(part.words for part in self.parts)

    def __len__(self) -> int:
        return len(self.parts)
