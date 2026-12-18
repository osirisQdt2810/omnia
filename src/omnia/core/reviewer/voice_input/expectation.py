"""What a card on screen asks to be answered with, and a spoken answer read against it (pure).

A page that can be answered by voice says so when it draws its question: an
:class:`Expectation` of one kind, with what it shows. When an answer is spoken, the seam reads
it against that expectation (:meth:`Expectation.resolve`) and hands the page a
:class:`Resolution`: the option picked, the order said, the number said, or the words. The page
applies it exactly as a tap or a key would, and grades it as it always does.

The kinds:

* ``choice`` — ``options`` as shown, in order: picked by number, letter or words
  (:class:`~.spoken.choice.SpokenChoice`);
* ``order`` — ``options`` are the lines as shown: every line, in the order said
  (:class:`~.spoken.order.SpokenOrder`);
* ``number`` — one value (:class:`~.spoken.number.SpokenNumber`), said alone or after a lead-in
  ("the answer is forty-two", "tôi nghĩ là 42"). ``options`` are the words that answer it too
  (an Accept list's other spellings, ``True``/``False``): one of those said is understood as
  words; anything else is not understood, so the card is asked again rather than failed;
* ``text`` — the words, as said. A page may name ``until`` words ("next", "done"): the answer
  is then said over as many takes as the learner needs, and only a take that ENDS with one of
  them closes it (understood, without that word). Any other take is ``partial``: not
  understood yet, and the page keeps what it heard. Such a page asks answer after answer (one
  per part of a long answer), so every take it gets says ``again``: a hands-free voice listens
  again once it is delivered.

An empty answer (nothing said) and "I don't know" are understood: a page takes them as its own
"I don't know". Words that fit none of these are not understood, and the page is told so.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.reviewer.voice_input.spoken.choice import (
    DONT_KNOW,
    DONT_KNOW_PHRASES,
    SpokenChoice,
)
from omnia.core.reviewer.voice_input.spoken.number import SpokenNumber
from omnia.core.reviewer.voice_input.spoken.order import SpokenOrder
from omnia.core.reviewer.voice_input.spoken.position import (
    LEAD_IN,
    SpokenPosition,
    words_of,
)

CHOICE = "choice"
ORDER = "order"
NUMBER = "number"
TEXT = "text"
KINDS = (CHOICE, ORDER, NUMBER, TEXT)
#: More options than any card shows: a declaration past it is refused, not trusted.
MAX_OPTIONS = 50
#: More closing words than a page needs, and longer than any word: refused, not trusted.
MAX_UNTIL = 8
MAX_UNTIL_CHARS = 24


@dataclass(frozen=True)
class Resolution:
    """A spoken answer, read against what the card expects.

    Attributes:
        kind: The expectation's kind.
        text: What was said (``""``: nothing); for ``number``, the answer without its lead-in.
        understood: Whether it answers the card. Not understood: the page is told, and asks
            again.
        dont_know: Nothing was said, or "I don't know" (understood: the page's own "0").
        index: ``choice``: the 0-based option picked, as shown.
        sequence: ``order``: the 0-based lines, in the order said.
        value: ``number``: the value said, or None when only words were said.
        partial: ``text`` with ``until`` words: a take that did not close the answer (the page
            keeps it).
        again: The page takes another answer after this one (``until`` words): a hands-free
            voice listens again.
    """

    kind: str
    text: str
    understood: bool
    dont_know: bool = False
    index: Optional[int] = None
    sequence: tuple[int, ...] = ()
    value: Optional[float] = None
    partial: bool = False
    again: bool = False

    def detail(self) -> dict[str, Any]:
        """The page's view of it (the ``omnia-voice`` event's keys; append-only).

        ``answer`` is the words the answer reads as: a number without its lead-in, a closed
        text without its closing word.
        """
        return {
            "kind": self.kind,
            "understood": self.understood,
            "dont_know": self.dont_know,
            "index": self.index,
            "sequence": list(self.sequence),
            "value": self.value,
            "partial": self.partial,
            "again": self.again,
            "answer": self.text,
        }


@dataclass(frozen=True)
class Expectation:
    """What a card asks to be answered with (see the module docstring).

    Attributes:
        kind: One of :data:`KINDS`.
        options: ``choice`` and ``order``: the options or lines, as shown.
        until: ``text`` only: the words that close an answer said over several takes, lower
            case (empty: every take is a whole answer).
    """

    kind: str
    options: tuple[str, ...] = ()
    until: tuple[str, ...] = ()

    @classmethod
    def from_payload(cls, data: Mapping[str, Any]) -> Expectation:
        """The expectation a page declared (a ``pycmd`` payload, so checked, never trusted).

        Raises:
            ValueError: An unknown kind, options of the wrong shape, a choice or order with
                fewer than two of them, or ``until`` words that are not single words of a
                ``text``.
        """
        kind = data.get("kind")
        if kind not in KINDS:
            raise ValueError(f"unknown kind of spoken answer: {kind!r}")
        options = data.get("options") or []
        if not isinstance(options, list) or len(options) > MAX_OPTIONS:
            raise ValueError("options must be a list of at most 50 strings")
        if not all(isinstance(option, str) for option in options):
            raise ValueError("options must be strings")
        if kind in (CHOICE, ORDER) and len(options) < 2:
            raise ValueError(f"a {kind} needs at least two options")
        return cls(str(kind), tuple(options), _until(kind, data.get("until")))

    def resolve(self, text: str, language: str = "") -> Resolution:
        """``text`` read against this expectation, in ``language``."""
        said = text.strip()
        if self.until:
            return self._said_until(said)
        if not said:
            return Resolution(self.kind, said, understood=True, dont_know=True)
        if self.kind == CHOICE:
            # The choice reads an option's own text before "I don't know", so an option
            # called "pass" or "skip" can still be picked.
            index = SpokenChoice(language).pick(said, self.options)
            if index == DONT_KNOW:
                return Resolution(self.kind, said, understood=True, dont_know=True)
            return Resolution(self.kind, said, index is not None, index=index)
        if tuple(words_of(said)) in DONT_KNOW_PHRASES:
            return Resolution(self.kind, said, understood=True, dont_know=True)
        if self.kind == ORDER:
            if SpokenPosition(language).of_phrase(said, len(self.options)) == 0:
                # "zero" alone: a card's "0 = I don't know".
                return Resolution(self.kind, said, understood=True, dont_know=True)
            sequence = SpokenOrder(language).sequence(said, len(self.options))
            return Resolution(
                self.kind, said, sequence is not None, sequence=tuple(sequence or ())
            )
        if self.kind == NUMBER:
            answer = _without_lead_in(said)
            value = SpokenNumber(language).parse(answer)
            words = _squashed(answer) in {_squashed(word) for word in self.options}
            return Resolution(
                self.kind, answer, value is not None or words, value=value
            )
        return Resolution(self.kind, said, understood=True)

    def _said_until(self, said: str) -> Resolution:
        """A take of an answer said until a closing word: closed, partial, or "I don't know".

        Nothing said is partial too (a pause in a long answer, not a skip); "I don't know"
        closes it as the page's own "I don't know".
        """
        if said and tuple(words_of(said)) in DONT_KNOW_PHRASES:
            return Resolution(
                self.kind, said, understood=True, dont_know=True, again=True
            )
        closed = _closed(said, self.until) if said else None
        if closed is None:
            return Resolution(
                self.kind, said, understood=False, partial=True, again=True
            )
        return Resolution(self.kind, closed, understood=True, again=True)


def _until(kind: Any, raw: Any) -> tuple[str, ...]:
    """The closing words a page declared, checked: single words of a ``text``, lower case."""
    if raw in (None, [], ()):
        return ()
    if kind != TEXT:
        raise ValueError("only a text answer may name the words that close it")
    if not isinstance(raw, list) or len(raw) > MAX_UNTIL:
        raise ValueError(f"until must be a list of at most {MAX_UNTIL} words")
    words = []
    for word in raw:
        found = words_of(word) if isinstance(word, str) else []
        if len(found) != 1 or len(word) > MAX_UNTIL_CHARS:
            raise ValueError("each closing word must be one word")
        words.append(found[0])
    return tuple(dict.fromkeys(words))


def _closed(text: str, until: tuple[str, ...]) -> Optional[str]:
    """``text`` without its closing word, when its last word is one of ``until``; else None.

    Whole trailing tokens only ("…the cache. Next." closes as "…the cache."), and what is
    left keeps its own words and punctuation, but not a comma or dash the closing word hung
    from.
    """
    tokens = text.split()
    if not tokens:
        return None
    last = words_of(tokens[-1])
    if not last or last[-1] not in until:
        return None
    return " ".join(tokens[:-1]).rstrip(" ,;:-–—")


def _without_lead_in(text: str) -> str:
    """``text`` without the words said before an answer ("the answer is", "I think").

    Whole leading tokens only, so a written number ("0.25", "1/4") is never split.
    """
    tokens = text.split()
    while len(tokens) > 1:
        words = words_of(tokens[0])
        if not words or not all(word in LEAD_IN for word in words):
            break
        tokens.pop(0)
    return " ".join(tokens)


def _squashed(text: str) -> str:
    """``text`` as a card compares a typed value: lower case, no spaces, no end stop."""
    return "".join(text.casefold().split()).rstrip(".")
