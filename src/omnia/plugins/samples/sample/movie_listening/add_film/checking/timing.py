"""A subtitle that runs early, late, or at another speed than its film (:class:`SubtitleTiming`).

Most subtitle files that "do not match" are right in every word and wrong by the same few seconds
everywhere: they were made for another release. A few stretches of the film are heard before any
clip is cut; each run of words found once in the subtitle near its time says how far off it is.
The same everywhere is a shift; growing along the film is another frame rate; both can be put
right. Anything else is another cut of the film, and is said.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from statistics import median

from omnia.core.intelligence.speech.pronunciation import SpokenWords
from omnia.plugins.samples.sample.movie_listening.add_film.hearing.line_builder import (
    SpokenWord,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing.pieces import Piece
from omnia.plugins.samples.sample.movie_listening.add_film.lines import FilmLine

#: Words in a run that must be the same.
_RUN = 3
#: How far a subtitle is looked for around a stretch, in seconds.
_REACH = 120.0
#: Gaps this close together are one answer, in seconds.
_TOGETHER = 0.7
#: Stretches this close to each other are one shift: a subtitle's own times are that loose.
_ONE_SHIFT = 1.5
#: Runs that must agree before a stretch says anything.
_VOTES = 3


@dataclass(frozen=True)
class TimeFit:
    """How to put a subtitle right: film time = its time * ``rate`` + ``offset``.

    Attributes:
        offset: Seconds to add.
        rate: What its times are multiplied by first (1: the same speed).
        sure: Whether enough of the film agreed.
    """

    offset: float = 0.0
    rate: float = 1.0
    sure: bool = False

    @property
    def needed(self) -> bool:
        """Whether it changes anything a learner would notice."""
        return self.sure and (abs(self.offset) >= 0.25 or abs(self.rate - 1) >= 0.0002)

    def apply(self, lines: Sequence[FilmLine]) -> list[FilmLine]:
        """``lines`` at the film's times."""
        return [line.moved(self.offset, self.rate) for line in lines]


class SubtitleTiming:
    """Finds how far a subtitle is from its film.

    Args:
        samples: How many stretches are heard.
        length: How long each is, in seconds.
    """

    def __init__(self, *, samples: int = 4, length: float = 45.0) -> None:
        self._samples = samples
        self._length = length
        self._words = SpokenWords()

    def stretches(self, lines: Sequence[FilmLine], duration: float) -> list[Piece]:
        """The stretches worth hearing: the ones with the most words, spread over the film."""
        if not lines or duration <= 0:
            return []
        first, last = lines[0].start, min(duration, lines[-1].end)
        share = max((last - first) / self._samples, self._length)
        found: list[Piece] = []
        begin = first
        while begin < last and len(found) < self._samples:
            part = [line for line in lines if begin <= line.start < begin + share]
            if part:
                best = max(
                    part,
                    key=lambda line: sum(
                        len(other.words)
                        for other in part
                        if line.start <= other.start < line.start + self._length
                    ),
                )
                end = min(duration, best.start + self._length)
                found.append(Piece(max(0.0, best.start), end))
            begin += share
        return [piece for piece in found if piece.end - piece.start >= 5]

    def fit(
        self, lines: Sequence[FilmLine], heard: Sequence[Sequence[SpokenWord]]
    ) -> TimeFit:
        """How to move ``lines`` so they stand where their words were ``heard`` (one list of
        words, in film time, for each stretch)."""
        points = []
        for words in heard:
            point = self._point(lines, words)
            if point is not None:
                points.append(point)
        if not points or len(points) < min(2, len(heard)):
            return TimeFit()
        gaps = [gap for _at, gap in points]
        if max(gaps) - min(gaps) <= _ONE_SHIFT:
            return TimeFit(offset=median(gaps), sure=True)
        return self._line(points)

    def _point(
        self, lines: Sequence[FilmLine], words: Sequence[SpokenWord]
    ) -> tuple[float, float] | None:
        """One stretch's answer: the subtitle's time there, and the seconds to add to it."""
        spoken = [
            (token.key, word.start)
            for word in words
            for token in self._words.of_text(word.text)
        ]
        if not spoken:
            return None
        begin, end = spoken[0][1] - _REACH, spoken[-1][1] + _REACH
        written = [
            (
                token.key,
                line.start + (line.end - line.start) * number / len(line.words),
            )
            for line in lines
            if begin <= line.start <= end
            for number, text in enumerate(line.words)
            for token in self._words.of_text(text)
        ]
        places: dict[tuple[str, ...], list[float]] = {}
        for at in range(len(written) - _RUN + 1):
            run = tuple(key for key, _ in written[at : at + _RUN])
            places.setdefault(run, []).append(written[at][1])
        votes = []
        for at in range(len(spoken) - _RUN + 1):
            run = tuple(key for key, _ in spoken[at : at + _RUN])
            votes += [(spoken[at][1] - there, there) for there in places.get(run, [])]
        best: list[tuple[float, float]] = []
        for gap, _there in votes:
            near = [vote for vote in votes if abs(vote[0] - gap) <= _TOGETHER]
            if len(near) > len(best):
                best = near
        if len(best) < _VOTES:
            return None
        return median(there for _gap, there in best), median(gap for gap, _ in best)

    @staticmethod
    def _line(points: list[tuple[float, float]]) -> TimeFit:
        """A gap that grows along the film: another speed. Unsure when it is not a line."""
        if len(points) < 3:
            return TimeFit()
        mean_at = sum(at for at, _ in points) / len(points)
        mean_gap = sum(gap for _, gap in points) / len(points)
        spread = sum((at - mean_at) ** 2 for at, _ in points)
        if not spread:
            return TimeFit()
        slope = sum((at - mean_at) * (gap - mean_gap) for at, gap in points) / spread
        offset = mean_gap - slope * mean_at
        worst = max(abs(gap - (slope * at + offset)) for at, gap in points)
        # Frame rates differ by at most 25 / 23.976.
        if worst > _TOGETHER or abs(slope) > 0.06:
            return TimeFit()
        return TimeFit(offset=offset, rate=1 + slope, sure=True)
