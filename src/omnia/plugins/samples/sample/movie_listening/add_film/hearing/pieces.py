"""A long sound cut where it is quiet (:class:`PieceCutter`). Pure.

A speech model takes a minute or two at a time, and a cut through a word loses it. So the sound is
cut at pauses, and a stretch where nobody can be speaking is not sent at all: it costs time, and a
model asked to write down silence invents words for it.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.plugins.samples.sample.movie_listening.add_film.hearing.speech_map import (
    SpeechMap,
)

#: Kept before and after what is heard, in seconds: a word's first sound is quiet.
_MARGIN = 0.25


@dataclass(frozen=True)
class Piece:
    """A stretch of the sound, in seconds from its start."""

    start: float
    end: float


class PieceCutter:
    """Cuts a sound into pieces.

    Args:
        longest: No piece is longer than this, in seconds.
        pause: A quiet this long ends a piece where the piece is long enough already, and
            always between two pieces when it is ``far`` long.
        enough: A piece this long ends at the next pause.
        far: A quiet this long is left out.
    """

    def __init__(
        self,
        *,
        longest: float = 60.0,
        pause: float = 0.4,
        enough: float = 40.0,
        far: float = 3.0,
    ) -> None:
        self._longest = longest
        self._pause = pause
        self._enough = enough
        self._far = far

    @classmethod
    def by_line(cls) -> PieceCutter:
        """Pieces as short as a line, for a model that gives no times: the piece's are the
        line's."""
        return cls(longest=8.0, pause=0.35, enough=1.2, far=1.0)

    def cut(self, speech: SpeechMap) -> list[Piece]:
        """The pieces of the sound, in order."""
        pieces: list[Piece] = []
        begun: float | None = None
        last = 0.0
        for start, end in self._voices(speech):
            if begun is not None and self._ends(begun, last, start, end):
                pieces.append(self._piece(begun, last, speech.length))
                begun = None
            if begun is None:
                begun = start
            # One unbroken stretch longer than a piece may be: cut it where it stands.
            while end - begun > self._longest:
                pieces.append(Piece(max(0.0, begun), begun + self._longest))
                begun += self._longest
            last = end
        if begun is not None:
            pieces.append(self._piece(begun, last, speech.length))
        return pieces

    def _ends(self, begun: float, last: float, start: float, end: float) -> bool:
        """Whether the piece begun ends at the quiet between ``last`` and ``start``."""
        quiet = start - last
        return (
            quiet >= self._far
            or (last - begun >= self._enough and quiet >= self._pause)
            or end - begun > self._longest
        )

    @staticmethod
    def _piece(start: float, end: float, length: float) -> Piece:
        return Piece(max(0.0, start - _MARGIN), min(length, end + _MARGIN))

    @staticmethod
    def _voices(speech: SpeechMap) -> list[tuple[float, float]]:
        """The stretches that may hold speech, breaks under 0.15 s closed and clicks left out."""
        found: list[tuple[float, float]] = []
        begun = None
        for index, loud in enumerate([*speech.loud, False]):
            if loud and begun is None:
                begun = index
            elif not loud and begun is not None:
                start, end = begun * speech.step, index * speech.step
                if found and start - found[-1][1] < 0.15:
                    found[-1] = (found[-1][0], end)
                else:
                    found.append((start, end))
                begun = None
        return [(start, end) for start, end in found if end - start >= 0.1]
