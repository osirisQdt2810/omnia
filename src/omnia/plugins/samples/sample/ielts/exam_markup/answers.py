"""The answer key of an IELTS Exam note: :class:`AnswerKey`, read from the Answers field.

One answer per question, in number order, split by ``||``::

    Harper || 14 / fourteen || (the) garden || B || B,D || TRUE || iv

* ``/`` splits the accepted alternatives: ``14 / fourteen``. An answer holds no ``/`` of its own.
* ``( )`` marks optional words, or letters: ``(the) garden`` accepts ``the garden`` and
  ``garden``, ``bike(s)`` accepts ``bikes`` and ``bike``. At most :data:`MAX_OPTIONAL` in one
  alternative, never nested, and never the whole answer.
* Two letters joined by a comma answer an ``mcq2`` pair, the questions ``n`` and ``n+1`` of one
  "Choose TWO letters" stem, in either order. ``B,D`` is ONE part of the field answering both,
  so the parts number one fewer than the questions for every pair.
* Case and spacing never count; spelling always does, as in the test: ``50`` is not ``fifty``
  unless the key lists both, and a hyphen or an apostrophe must be there. A curly apostrophe is
  the straight one, and the Unicode hyphens are ``-``: the glyph is not the spelling.
* The field may hold inline HTML, as Anki stores it: tags are dropped and the common entities
  read before the key is used.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from .errors import MarkupError

#: How many optional parts one alternative may hold (each one doubles its forms).
MAX_OPTIONAL = 4

_TAG = re.compile(r"<[^>]*>")
_ENTITIES: Mapping[str, str] = {
    "&nbsp;": " ",
    "&amp;": "&",
    "&lt;": "<",
    "&gt;": ">",
    "&quot;": '"',
    "&#39;": "'",
    "&apos;": "'",
}
_ENTITY = re.compile("|".join(re.escape(entity) for entity in _ENTITIES))
_PAIR = re.compile(r"([A-Za-z])\s*,\s*([A-Za-z])")
_OPTIONAL = re.compile(r"\(([^()]*)\)")
_SPACES = re.compile(r"\s+")
#: Glyphs a keyboard or a word processor gives for the same apostrophe or hyphen.
_SAME_GLYPH = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "‐": "-", "‑": "-"})


@dataclass(frozen=True)
class Answer:
    """The key to one question.

    ``text`` is the key as written, in plain text, for showing it back. ``forms`` is every
    answer it accepts, folded (lower case, single spaces, one apostrophe and one hyphen), in a
    fixed order: the alternatives as written, and within one the form keeping every optional
    part first, then the form dropping part ``i`` when bit ``i`` of a counter is set. ``pair``
    holds both questions of an ``mcq2`` pair, whose forms are its two letters; it is empty for
    any other question.
    """

    number: int
    text: str
    forms: tuple[str, ...]
    pair: tuple[int, ...] = ()

    @classmethod
    def written(cls, place: int, number: int, plain: str) -> Answer:
        """Question ``number``'s answer from the key part at ``place``, as plain text."""
        if not plain:
            raise MarkupError(place, f"question {number} has no answer")
        forms: list[str] = []
        for alternative in plain.split("/"):
            if not alternative.strip():
                raise MarkupError(place, f"question {number} has an empty alternative")
            for form in _Alternative(place, number, alternative).forms():
                if form not in forms:
                    forms.append(form)
        return cls(number, plain, tuple(forms))

    @classmethod
    def paired(
        cls, place: int, plain: str, letters: re.Match[str], numbers: Sequence[int]
    ) -> tuple[Answer, Answer]:
        """The answers of an ``mcq2`` pair, for the first two of ``numbers``."""
        if len(numbers) < 2:
            raise MarkupError(
                place, f"question {numbers[0]}: a pair of letters answers two questions"
            )
        forms = (letters[1].lower(), letters[2].lower())
        if forms[0] == forms[1]:
            raise MarkupError(
                place, f"question {numbers[0]}: a pair names two different letters"
            )
        pair = (numbers[0], numbers[1])
        return cls(pair[0], plain, forms, pair), cls(pair[1], plain, forms, pair)


@dataclass(frozen=True)
class AnswerKey:
    """The answers of a sheet's questions, in number order."""

    answers: tuple[Answer, ...]

    @classmethod
    def parse(cls, text: str, numbers: Sequence[int]) -> AnswerKey:
        """Read an Answers field against the questions it answers, in order.

        ``numbers`` is the sheet's ``numbers()``: the parts answer them in turn, a pair of
        letters two at once.

        Raises:
            MarkupError: at the first part that does not parse, or when the parts answer more or
                fewer questions than ``numbers`` holds.
        """
        parts = text.split("||") if text.strip() else []
        answers: list[Answer] = []
        for place, part in enumerate(parts, start=1):
            if len(answers) >= len(numbers):
                raise MarkupError(
                    place, f"the key has more answers than its {len(numbers)} questions"
                )
            plain = _plain(part)
            letters = _PAIR.fullmatch(plain)
            if letters is None:
                answers.append(Answer.written(place, numbers[len(answers)], plain))
            else:
                answers.extend(
                    Answer.paired(place, plain, letters, numbers[len(answers) :])
                )
        if len(answers) < len(numbers):
            raise MarkupError(
                max(len(parts), 1),
                f"the key answers {len(answers)} of {len(numbers)} questions",
            )
        return cls(tuple(answers))

    def answer(self, number: int) -> Answer:
        """The key to question ``number``.

        Raises:
            KeyError: the key does not answer ``number``.
        """
        for answer in self.answers:
            if answer.number == number:
                return answer
        raise KeyError(number)

    def accepts(self, number: int, given: str) -> bool:
        """Whether ``given`` answers question ``number`` right, on its own.

        Either letter of an ``mcq2`` pair is right for either of its questions here; marking a
        whole paper, :meth:`mark` counts each letter once.

        Raises:
            KeyError: the key does not answer ``number``.
        """
        return _fold(given) in self.answer(number).forms

    def mark(self, given: Mapping[int, str]) -> dict[int, bool]:
        """Mark a whole paper: ``{question: right}`` for every question of the key.

        A question ``given`` lacks is wrong. In an ``mcq2`` pair a letter scores once: ``B`` for
        both questions of a ``B,D`` pair is one right and one wrong.
        """
        marks: dict[int, bool] = {}
        taken: set[tuple[tuple[int, ...], str]] = set()
        for answer in self.answers:
            said = _fold(given.get(answer.number, ""))
            right = said in answer.forms
            if right and answer.pair:
                right = (answer.pair, said) not in taken
                taken.add((answer.pair, said))
            marks[answer.number] = right
        return marks


class _Alternative:
    """One accepted alternative of a written answer, with its optional parts in ``( )``."""

    def __init__(self, place: int, number: int, text: str) -> None:
        pieces = _OPTIONAL.split(text.strip())
        self._fixed, self._optional = pieces[0::2], pieces[1::2]
        if any("(" in piece or ")" in piece for piece in self._fixed):
            raise MarkupError(place, f"question {number}: a ( ) is unclosed or nested")
        if not all(part.strip() for part in self._optional):
            raise MarkupError(place, f"question {number}: a ( ) holds nothing")
        if len(self._optional) > MAX_OPTIONAL:
            raise MarkupError(
                place, f"question {number}: {MAX_OPTIONAL} optional parts at most"
            )
        self._place = place
        self._number = number

    def forms(self) -> list[str]:
        """Every form, folded: all optional parts kept first, then bit ``i`` dropping part ``i``."""
        forms: list[str] = []
        for dropped in range(2 ** len(self._optional)):
            pieces = [self._fixed[0]]
            for index, part in enumerate(self._optional):
                pieces += ["" if dropped >> index & 1 else part, self._fixed[index + 1]]
            form = _fold("".join(pieces))
            if not form:
                raise MarkupError(
                    self._place,
                    f"question {self._number}: an answer needs a word outside ( )",
                )
            forms.append(form)
        return forms


def _plain(text: str) -> str:
    """A stored field part as plain text: tags dropped, entities read, spacing single."""
    decoded = _ENTITY.sub(lambda entity: _ENTITIES[entity[0]], _TAG.sub("", text))
    return _SPACES.sub(" ", decoded).strip()


def _fold(text: str) -> str:
    """``text`` as answers are compared: case, spacing and apostrophe or hyphen glyphs aside."""
    return _SPACES.sub(" ", text.translate(_SAME_GLYPH)).strip().lower()
