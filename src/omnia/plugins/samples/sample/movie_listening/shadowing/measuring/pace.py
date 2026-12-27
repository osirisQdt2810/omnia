"""How fast a line was said, against the original (:class:`Pace`, pure).

Both are measured between the same two words: the first and the last that were heard. The time from
one word's start to the next is what a speech model tells of both, so a pause is such a time that
is longer than the original's, scaled to the learner's own speed. The last word's own length is in
neither.

Tried on six lines read by two system voices at three speeds, with stops put in: the same speed
gives 100 %, a third slower about 75 %, twice as fast about 60 %, and a stop of 0.8 s inside a
phrase is found every time.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from statistics import median
from typing import ClassVar, Optional

from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.line import (
    SpokenLine,
)

#: When a word of the line was said: its start and its end, in seconds of the recording.
Said = Optional[tuple[float, float]]


@dataclass(frozen=True)
class Pause:
    """A stop the original does not have.

    Attributes:
        before: The word after it.
        seconds: How much longer than the original.
    """

    before: int
    seconds: float


@dataclass(frozen=True)
class Pace:
    """The learner's time and the original's.

    Attributes:
        mine: Seconds between the starts of the first and the last word heard.
        theirs: The original's between the same two, at the speed it was played.
        pauses: Where the learner stopped and the original does not.
    """

    mine: float
    theirs: float
    pauses: tuple[Pause, ...] = ()

    #: So far from the original's time costs nothing.
    FREE: ClassVar[float] = 0.15
    #: What one extra pause costs, and how many count.
    PAUSE_COST: ClassVar[float] = 0.2
    MOST_PAUSES: ClassVar[int] = 3
    #: A stop is a pause from here on, in seconds.
    PAUSE: ClassVar[float] = 0.4
    #: The fewest words heard that say anything about a pace.
    LEAST_WORDS: ClassVar[int] = 3

    @classmethod
    def of(cls, line: SpokenLine, said: Sequence[Said]) -> Optional[Pace]:
        """The pace of ``said``, for each word of ``line`` when it was said; None when it cannot
        be told: one side has no times, or hardly a word was heard."""
        heard = [(i, when[0]) for i, when in enumerate(said) if when is not None]
        if not line.starts or len(heard) < cls.LEAST_WORDS:
            return None
        (first, begun), (last, ended) = heard[0], heard[-1]
        theirs = line.starts[last] - line.starts[first]
        if theirs <= 0 or ended <= begun:
            return None
        return cls(ended - begun, theirs, cls._pauses(line, heard))

    @classmethod
    def _pauses(
        cls, line: SpokenLine, heard: list[tuple[int, float]]
    ) -> tuple[Pause, ...]:
        steps = [
            (i, at - before_at, line.starts[i] - line.starts[before], before)
            for (before, before_at), (i, at) in pairwise(heard)
        ]
        own = [mine / theirs for _i, mine, theirs, _b in steps if theirs > 0]
        speed = median(own) if own else 1.0
        found: list[Pause] = []
        for i, mine, theirs, before in steps:
            pause = Pause(i, round(mine - theirs * speed, 1))
            # A word nobody heard stands in between: its time is not a pause.
            if (
                i != before + 1
                or mine - theirs * speed <= cls.PAUSE
                or line.stops_after(before)
            ):
                continue
            # A model's word times wobble: one silence can show at two words side by side.
            if found and found[-1].before == before:
                if found[-1].seconds >= pause.seconds:
                    continue
                found.pop()
            found.append(pause)
        return tuple(found)

    @property
    def ratio(self) -> float:
        """Over 1: slower than the original. A pause counts as a pause, not as slow speech too."""
        return (self.mine - sum(p.seconds for p in self.pauses)) / self.theirs

    @property
    def share(self) -> float:
        """0 to 1: all of it near the original's time, nothing at twice it, or at none."""
        off = max(0.0, abs(self.ratio - 1) - self.FREE) / (1 - self.FREE)
        paused = min(len(self.pauses), self.MOST_PAUSES) * self.PAUSE_COST
        return max(0.0, 1 - off - paused)
