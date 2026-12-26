"""A film's lines gathered into scenes (:class:`SceneCutter`). Pure.

A scene is cut where nobody speaks, so no line is ever cut in two and a stretch with no words is
in no clip. Short exchanges stand alone when they are far from the next one, and join it when they
are not: a card of one line is no scene.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from omnia.plugins.samples.sample.movie_listening.add_film.lines import FilmLine

#: Kept before the first line and after the last one, in seconds.
_BEFORE, _AFTER = 0.8, 1.0
#: Fewer words than this are not worth a card by themselves.
_LEAST_WORDS = 4
#: A line that ends a sentence, whatever closes after its mark.
_ENDS = re.compile(r"[.!?…][\"'”’)\]]*\s*$")


@dataclass(frozen=True)
class Scene:
    """One clip's worth of film: from ``start`` to ``end`` seconds, with its lines.

    ``title`` and ``about`` (who, where, what is going on) say where the learner is; ``""``:
    nobody named it.
    """

    start: float
    end: float
    lines: tuple[FilmLine, ...]
    title: str = ""
    about: str = ""

    @property
    def length(self) -> float:
        """How long the clip is, in seconds."""
        return self.end - self.start

    @property
    def words(self) -> int:
        """How many words are said in it."""
        return sum(len(line.words) for line in self.lines)

    @property
    def too_little(self) -> bool:
        """Whether there is too little said in it to study."""
        return self.words < _LEAST_WORDS


class SceneCutter:
    """Gathers lines into scenes.

    Args:
        longest: No scene spans more than this from its first line to its last, in seconds
            (one line longer than it stands alone).
        enough: A scene this long ends at the next pause.
        pause: What a pause is then, in seconds.
        far: A quiet this long always ends a scene.
        short: A scene under this joins a neighbour less than ``near`` away.
        near: How far that may be, in seconds.
        sentences: Whether a scene that is long enough ends only after a whole sentence.
    """

    def __init__(
        self,
        *,
        longest: float = 90.0,
        enough: float = 30.0,
        pause: float = 1.5,
        far: float = 6.0,
        short: float = 15.0,
        near: float = 15.0,
        sentences: bool = False,
    ) -> None:
        self._longest = longest
        self._enough = enough
        self._pause = pause
        self._far = far
        self._short = short
        self._near = near
        self._sentences = sentences

    @classmethod
    def of_talk(cls) -> SceneCutter:
        """The cutter of a podcast. People there talk on with hardly a pause, so a part ends at
        the first breath after a whole sentence once it is long enough."""
        return cls(longest=75.0, enough=35.0, pause=0.25, sentences=True)

    def cut(self, lines: Sequence[FilmLine], duration: float) -> list[Scene]:
        """The scenes of ``lines`` (in time order) in a film ``duration`` seconds long."""
        groups: list[list[FilmLine]] = []
        for line in lines:
            if groups and not self._breaks(groups[-1], line):
                groups[-1].append(line)
            else:
                groups.append([line])
        groups = self._joined(groups)
        scenes = []
        for index, group in enumerate(groups):
            before = groups[index - 1][-1].end if index else 0.0
            after = groups[index + 1][0].start if index + 1 < len(groups) else duration
            # Never over a neighbour's words: its line would be heard and not shown.
            scenes.append(
                Scene(
                    max(0.0, before, group[0].start - _BEFORE),
                    min(duration, max(group[-1].end, after), group[-1].end + _AFTER),
                    tuple(group),
                )
            )
        return scenes

    def _breaks(self, group: list[FilmLine], line: FilmLine) -> bool:
        quiet = line.start - group[-1].end
        return (
            quiet > self._far
            or line.end - group[0].start > self._longest
            or (
                self._length(group) >= self._enough
                and quiet > self._pause
                and (not self._sentences or bool(_ENDS.search(group[-1].text)))
            )
        )

    def _joined(self, groups: list[list[FilmLine]]) -> list[list[FilmLine]]:
        """Short scenes put with the nearer neighbour, while one is near enough."""
        joined = [list(group) for group in groups]
        index = 0
        while index < len(joined):
            group = joined[index]
            if self._length(group) >= self._short:
                index += 1
                continue
            sides = [
                (gap, other)
                for other in (index - 1, index + 1)
                if 0 <= other < len(joined)
                for gap in (self._gap(joined, index, other),)
                if gap <= self._near and self._fits(joined, index, other)
            ]
            if not sides:
                index += 1
                continue
            other = min(sides)[1]
            first, second = min(index, other), max(index, other)
            joined[first] += joined.pop(second)
            index = first
        return joined

    @staticmethod
    def _length(group: list[FilmLine]) -> float:
        return group[-1].end - group[0].start

    @staticmethod
    def _gap(groups: list[list[FilmLine]], one: int, other: int) -> float:
        first, second = min(one, other), max(one, other)
        return groups[second][0].start - groups[first][-1].end

    def _fits(self, groups: list[list[FilmLine]], one: int, other: int) -> bool:
        first, second = min(one, other), max(one, other)
        return groups[second][-1].end - groups[first][0].start <= self._longest
