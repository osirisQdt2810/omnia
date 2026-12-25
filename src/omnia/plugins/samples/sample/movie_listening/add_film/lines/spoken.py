"""One spoken line of a film (:class:`FilmLine`). Pure."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional


@dataclass(frozen=True)
class FilmLine:
    """What is said between two moments of the film.

    Attributes:
        start: Seconds from the film's start.
        end: Seconds from the film's start.
        text: The English words.
        vi: The Vietnamese line under it, or ``""``.
        starts: When each word of ``text`` (cut at spaces) begins, in film seconds; empty when
            nobody timed them.
        sure: How sure the speech model was of its words, 0 to 1; None when no model wrote the
            line, or it does not say.
    """

    start: float
    end: float
    text: str
    vi: str = ""
    starts: tuple[float, ...] = ()
    sure: Optional[float] = None

    @property
    def words(self) -> tuple[str, ...]:
        """The words, as the card shows them."""
        return tuple(self.text.split())

    @property
    def timed(self) -> bool:
        """Whether every word has its time."""
        return bool(self.starts) and len(self.starts) == len(self.words)

    def moved(self, offset: float, rate: float = 1.0) -> FilmLine:
        """The line at ``time * rate + offset``: a subtitle put right against its film."""
        return replace(
            self,
            start=max(0.0, self.start * rate + offset),
            end=max(0.0, self.end * rate + offset),
            starts=tuple(max(0.0, at * rate + offset) for at in self.starts),
        )
