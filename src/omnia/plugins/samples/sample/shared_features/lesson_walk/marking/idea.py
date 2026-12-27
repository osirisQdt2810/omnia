"""One idea of a lesson, as the card's page reports it: :class:`Idea`.

The page parses its own note and says what each idea asks (the ``begin`` message). It is template
code a learner may edit, so everything is checked: a list that cannot be read is refused whole
(the page then works by hand) rather than read with its places shifted.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.reviewer.voice_input import CHOICE, NUMBER, ORDER, TEXT, Expectation
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.words import (
    WordsSaid,
)

#: More ideas than any card has (a film's scene asks a line at a time).
MAX_IDEAS = 120
#: More accepted forms, or options, than an idea shows.
MAX_FORMS = 24
#: More things a free answer is checked for than a teacher looks for at once.
MAX_CHECKS = 8
#: The longest answer or option (a whole answer said again) and label.
MAX_TEXT = 2400
MAX_LABEL = 60
#: How much of the text an answer belongs to is kept, for a speech model's hint.
MAX_CONTEXT = 1500
#: The kinds of answer that are neither words nor a pick: one value, or every line in order.
KINDS = (NUMBER, ORDER)


@dataclass(frozen=True)
class Idea:
    """What one idea asks for.

    Attributes:
        label: Its short name on the card ("Day"), as a grade is explained by.
        answer: The answer, as written; ``""``: nothing to hear or grade it by.
        accepts: Other answers that count as much.
        options: What it is picked from, as shown; none: it is typed or said.
        loose: Punctuation does not count (a sentence written down from hearing it).
        context: Text the answer belongs to (the line with its gap).
        free: Answered in the learner's own words: no key, only :attr:`checks`.
        by_words: Said again word for word: right by its share of :attr:`answer`'s words.
        question: What was asked, for whoever judges a free answer.
        role: What this idea is in its exercise ("Part 1"), for the same.
        checks: What a good answer does, each true or not of the one given.
        facts: The checks are facts it must state, of a subject other than the language.
        full: A full answer, for whoever judges a free one: it is never a key to match.
        kind: ``"number"``: one value; ``"order"``: every line of :attr:`options`, whose right
            order :attr:`answer` gives by their places ("3 1 2"); ``""``: anything else.
        near: How far from its value a number still counts.
        of: How many words of :attr:`answer` are asked, when the page shows the others; 0: all.
    """

    label: str
    answer: str
    accepts: tuple[str, ...] = ()
    options: tuple[str, ...] = ()
    loose: bool = False
    context: str = ""
    free: bool = False
    by_words: bool = False
    question: str = ""
    role: str = ""
    checks: tuple[str, ...] = ()
    facts: bool = False
    full: str = ""
    kind: str = ""
    near: float = 0.0
    of: int = 0

    @property
    def expects(self) -> Optional[Expectation]:
        """What an answer said aloud is read as, where it is not read as words."""
        if self.kind == ORDER:
            return Expectation(ORDER, self.options)
        if self.kind == NUMBER:
            return Expectation(NUMBER, self.answers)
        return Expectation(CHOICE, self.options) if len(self.options) > 1 else None

    def declined(self, heard: str) -> bool:
        """Whether ``heard`` is "I don't know", in place of an answer: to a question of facts, or
        one picked from options (which may be called that itself)."""
        expects = Expectation(TEXT) if self.facts else self.expects
        return expects is not None and expects.resolve(heard).dont_know

    def said(self, heard: str) -> tuple[str, bool]:
        """An answer of a :attr:`kind` said aloud: how it reads on the card, and whether it is
        right. Nothing, or "I don't know", is no answer."""
        expects = self.expects
        if expects is None:
            return heard, False
        said = expects.resolve(heard)
        if said.dont_know:
            return "", False
        if self.kind == ORDER:
            text = self.places(said.sequence)
            return text, bool(text) and text == self.answer
        if _squashed(said.text) in {_squashed(answer) for answer in self.answers}:
            return said.text, True
        if said.value is None:
            return said.text, False
        key = _number(self.answer)
        right = key is not None and math.isclose(
            said.value, key, rel_tol=1e-9, abs_tol=self.near
        )
        return f"{said.value:.12g}", right

    @staticmethod
    def places(sequence: Sequence[int]) -> str:
        """0-based places of lines as an order's answer writes them: "3 1 2"."""
        return " ".join(str(place + 1) for place in sequence)

    def in_words(self, text: str) -> str:
        """An answer for whoever does not see the card: an order's places as its lines."""
        places = text.split()
        if self.kind != ORDER or not all(
            place.isdigit() and 0 < int(place) <= len(self.options) for place in places
        ):
            return text
        return ", then ".join(self.options[int(place) - 1] for place in places)

    @property
    def answers(self) -> tuple[str, ...]:
        """Every answer that counts, the note's own first."""
        return tuple(text for text in (self.answer, *self.accepts) if text)

    @property
    def words(self) -> int:
        """How many words it asks, for a card graded by its words; one, when it is not judged
        word by word."""
        if not self.by_words:
            return 1
        return self.of or max(1, WordsSaid.compare(self.answer, "").of)

    def is_answer(self, option: Optional[int]) -> bool:
        """Whether the 0-based ``option`` is the answer (None: nothing was picked)."""
        if option is None or not 0 <= option < len(self.options):
            return False
        picked = _plain(self.options[option])
        return picked in {_plain(answer) for answer in self.answers}

    @classmethod
    def parse_all(cls, reported: Any) -> Optional[tuple[Idea, ...]]:
        """The ideas a page reported, in order; None when they cannot be read."""
        if not isinstance(reported, list) or not 0 < len(reported) <= MAX_IDEAS:
            return None
        ideas = tuple(cls.parse(each, at) for at, each in enumerate(reported))
        if any(idea is None for idea in ideas):
            return None
        return tuple(idea for idea in ideas if idea is not None)

    @classmethod
    def parse(cls, data: Any, index: int) -> Optional[Idea]:
        """One idea (``index``: its place, its name when it has none); None: unreadable."""
        if not isinstance(data, Mapping):
            return None
        answer = _text(data.get("answer"), MAX_TEXT)
        accepts = _texts(data.get("accepts"))
        options = _texts(data.get("options"))
        checks = _texts(data.get("checks"))
        if answer is None or accepts is None or options is None or checks is None:
            return None
        kind = str(data.get("kind") or "")
        near, of = data.get("near") or 0, data.get("of")
        if kind and (kind not in KINDS or not answer):
            return None
        if kind == ORDER and len(options) < 2:
            return None
        if isinstance(near, bool) or not isinstance(near, (int, float)):
            return None
        free = data.get("free") is True
        if len(checks) > MAX_CHECKS or (free and not checks):
            return None
        return cls(
            label=str(data.get("label") or "").strip()[:MAX_LABEL] or str(index + 1),
            answer=answer,
            accepts=accepts,
            options=options,
            loose=data.get("loose") is True,
            context=str(data.get("context") or "").strip()[:MAX_CONTEXT],
            free=free,
            by_words=data.get("words") is True and bool(answer),
            question=str(data.get("question") or "").strip()[:MAX_CONTEXT],
            role=str(data.get("role") or "").strip()[:MAX_LABEL],
            checks=checks,
            facts=data.get("facts") is True,
            full=str(data.get("full") or "").strip()[:MAX_CONTEXT],
            kind=kind,
            near=max(0.0, float(near)),
            of=max(0, of) if type(of) is int else 0,
        )


def _text(value: Any, longest: int) -> Optional[str]:
    """``value`` as text (None reads as ``""``); None when it is not one, or too long."""
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > longest:
        return None
    return value.strip()


def _texts(value: Any) -> Optional[tuple[str, ...]]:
    """A list of texts, places kept; None when one cannot be read."""
    if value is None:
        return ()
    if not isinstance(value, list) or len(value) > MAX_FORMS:
        return None
    texts = [_text(each, MAX_TEXT) for each in value]
    if any(text is None for text in texts):
        return None
    return tuple(text for text in texts if text is not None)


def _number(text: str) -> Optional[float]:
    """The value written as ``text`` (0.25, 1e-5, 1/4), or None."""
    try:
        return float(text)
    except ValueError:
        return Expectation(NUMBER).resolve(text).value


def _squashed(text: str) -> str:
    return "".join(text.casefold().split())


def _plain(text: str) -> str:
    return " ".join(text.casefold().split())
