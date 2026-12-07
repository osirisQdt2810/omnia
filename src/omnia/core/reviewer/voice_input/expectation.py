"""What a card on screen asks to be answered with, and a spoken answer read against it (pure).

A page that can be answered by voice says so when it draws its question: an
:class:`Expectation` of one kind, with what it shows. When an answer is spoken, the seam reads
it against that expectation (:meth:`Expectation.resolve`) and hands the page a
:class:`Resolution`: the option picked, the order said, the number said, or the words. The page
applies it exactly as a tap or a key would, and grades it as it always does.

The kinds:

* ``choice`` — ``options`` as shown, in order: picked by number, letter or words
  (:class:`~.spoken_choice.SpokenChoice`);
* ``order`` — ``options`` are the lines as shown: every line, in the order said
  (:class:`~.spoken_order.SpokenOrder`);
* ``number`` — one value (:class:`~.spoken_number.SpokenNumber`), said alone or after a lead-in
  ("the answer is forty-two", "tôi nghĩ là 42"). ``options`` are the words that answer it too
  (an Accept list's other spellings, ``True``/``False``): one of those said is understood as
  words; anything else is not understood, so the card is asked again rather than failed;
* ``text`` — the words, as said.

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
    """

    kind: str
    text: str
    understood: bool
    dont_know: bool = False
    index: Optional[int] = None
    sequence: tuple[int, ...] = ()
    value: Optional[float] = None

    def detail(self) -> dict[str, Any]:
        """The page's view of it (the ``omnia-voice`` event's keys; append-only)."""
        return {
            "kind": self.kind,
            "understood": self.understood,
            "dont_know": self.dont_know,
            "index": self.index,
            "sequence": list(self.sequence),
            "value": self.value,
        }


@dataclass(frozen=True)
class Expectation:
    """What a card asks to be answered with (see the module docstring).

    Attributes:
        kind: One of :data:`KINDS`.
        options: ``choice`` and ``order``: the options or lines, as shown.
    """

    kind: str
    options: tuple[str, ...] = ()

    @classmethod
    def from_payload(cls, data: Mapping[str, Any]) -> Expectation:
        """The expectation a page declared (a ``pycmd`` payload, so checked, never trusted).

        Raises:
            ValueError: An unknown kind, options of the wrong shape, or a choice or order with
                fewer than two of them.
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
        return cls(str(kind), tuple(options))

    def resolve(self, text: str, language: str = "") -> Resolution:
        """``text`` read against this expectation, in ``language``."""
        said = text.strip()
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
