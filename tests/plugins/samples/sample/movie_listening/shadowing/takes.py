"""Takes for the Shadowing tests: a line, and the words a model would have heard."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from omnia.core.intelligence.providers.stt.provider import TimedWord
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring import SpokenLine

#: "Theo, the boat takes two bags": a word begins each half second.
LINE = SpokenLine(
    ("Theo,", "the", "boat", "takes", "two", "bags."),
    (0.0, 0.5, 1.0, 1.5, 2.0, 2.5),
    3.0,
)


def said(
    text: str, starts: Optional[Sequence[float]] = None, step: float = 0.5
) -> tuple[TimedWord, ...]:
    """The words of ``text``, one each ``step`` seconds from 1.0 on, or at ``starts``."""
    words = text.split()
    times = starts or [1.0 + step * n for n in range(len(words))]
    return tuple(
        TimedWord(word, at, at + 0.3) for word, at in zip(words, times, strict=True)
    )
