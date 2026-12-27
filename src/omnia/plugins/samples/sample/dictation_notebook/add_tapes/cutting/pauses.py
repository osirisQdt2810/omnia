"""A sound of lettered sentences cut where nobody speaks (:class:`PauseCutter`). Pure.

"A. He's tying his shoelaces. B. …" is spoken with a pause after every letter and every sentence. A
letter never lasts as long as the shortest sentence, so the stretches of sound tell by themselves
which is which. Word times of a speech model would not do: they start a line up to half a second
early (measured on 200 such sounds, of which these pauses cut every one).
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import ClassVar, Optional

from omnia.core.system.native_runtimes.audio_codec.film import SoundLevels

#: From when to when, in seconds.
Stretch = tuple[float, float]


class PauseCutter:
    """Finds the sentences of a sound.

    Args:
        levels: The sound's levels.
    """

    #: What counts as silence (dBFS), the usual first; the others for a noisy or a faint sound.
    _QUIET: ClassVar[tuple[int, ...]] = (-52, -48, -56, -44, -40, -36)
    #: The shortest pause, and the shortest stretch that is no click.
    _PAUSE: ClassVar[float] = 0.25
    _CLICK: ClassVar[float] = 0.08
    #: A letter lasts so long at most, and a sentence at least.
    _LETTER: ClassVar[float] = 0.7
    _SENTENCE: ClassVar[float] = 0.8
    #: Kept before and after a sentence, so that its first and last sounds are whole.
    BEFORE: ClassVar[float] = 0.12
    AFTER: ClassVar[float] = 0.15

    def __init__(self, levels: SoundLevels) -> None:
        self._levels = levels

    @property
    def length(self) -> float:
        """The sound's length in seconds."""
        return len(self._levels.whole) * self._levels.step

    def sentences(self, count: int) -> Optional[list[Stretch]]:
        """The ``count`` sentences, each without its letter; None when they are not to be told.

        What stands before the first letter (an announcement) is left out: the last run of
        letter and sentence, ``count`` times, is the one.
        """
        for quiet in self._QUIET:
            spoken = self.spoken(quiet)
            for first in range(len(spoken) - 2 * count, -1, -1):
                run = spoken[first : first + 2 * count]
                if self._alternates(run):
                    return [self._padded(run, 2 * n + 1) for n in range(count)]
        return None

    def spoken(self, quiet: int) -> list[Stretch]:
        """Every stretch louder than ``quiet``, over pauses shorter than the shortest."""
        found: list[Stretch] = []
        for start, end in self._loud(quiet):
            if found and start - found[-1][1] < self._PAUSE:
                found[-1] = (found[-1][0], end)
            else:
                found.append((start, end))
        return [s for s in found if s[1] - s[0] > self._CLICK]

    def _loud(self, quiet: int) -> Iterator[Stretch]:
        step, start = self._levels.step, -1
        for index, level in enumerate((*self._levels.whole, -90)):
            if level > quiet and start < 0:
                start = index
            elif level <= quiet and start >= 0:
                yield start * step, index * step
                start = -1

    def _alternates(self, run: Sequence[Stretch]) -> bool:
        lasts = [end - start for start, end in run]
        return all(one <= self._LETTER for one in lasts[::2]) and all(
            one >= self._SENTENCE for one in lasts[1::2]
        )

    def _padded(self, run: Sequence[Stretch], at: int) -> Stretch:
        """Stretch ``at`` with its margins, never over a neighbour."""
        start, end = run[at]
        after = run[at + 1][0] if at + 1 < len(run) else self.length
        return max(run[at - 1][1], start - self.BEFORE), min(after, end + self.AFTER)
