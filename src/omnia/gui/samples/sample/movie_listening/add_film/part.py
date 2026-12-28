"""Which part of a film is made (:class:`FilmPart`), and what it comes to (:class:`Estimate`). Pure."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, ClassVar, Optional

from omnia.core.language.i18n import t
from omnia.core.language.notes.tables import clock
from omnia.plugins.samples.sample.movie_listening.add_film.config import (
    CLEAR,
    SMALL,
    SOUND,
)
from omnia.plugins.samples.sample.movie_listening.add_film.scenes import SceneCutter
from omnia.plugins.samples.sample.movie_listening.scene.fields import FilmLine


def seconds_of(text: str) -> Optional[float]:
    """``1:02:03``, ``12:30`` or ``45`` as seconds; None when it is empty or not a time."""
    parts = text.strip().split(":")
    if not text.strip() or len(parts) > 3:
        return None
    try:
        values = [float(part) for part in parts]
    except ValueError:
        return None
    # "nan" and "inf" are numbers to Python, and no times.
    if any(not 0 <= value < float("inf") for value in values):
        return None
    total = 0.0
    for value in values:
        total = total * 60 + value
    return total


class FilmPart:
    """From where to where, as two handles or two typed times.

    Args:
        duration: How long the film is, in seconds.
    """

    #: What is tried first, in seconds, and the shortest film that is offered for.
    TRIED: ClassVar[float] = 300.0
    WORTH_TRYING: ClassVar[float] = 480.0

    def __init__(self, duration: float) -> None:
        self.duration = duration
        self.start = 0.0
        self._until = duration
        #: What was typed and is no time, by the end it was typed at.
        self._wrong: dict[str, str] = {}

    @property
    def end(self) -> Optional[float]:
        """Where to stop, or None: at the film's end."""
        return None if self._until >= self.duration else self._until

    @property
    def length(self) -> float:
        """How long it is, in seconds."""
        return max(0.0, self._until - self.start)

    @property
    def whole(self) -> bool:
        """Whether it is all of the film."""
        return self.start <= 0 and self.end is None

    def put(self, end: str, seconds: float) -> None:
        """Move the handle ``end`` (``"from"`` or ``"to"``) to ``seconds``."""
        self._wrong.pop(end, None)
        at = min(max(0.0, seconds), self.duration)
        if end == "from":
            self.start = at
        else:
            self._until = at

    def type(self, end: str, text: str) -> None:
        """Take what was typed at ``end``: a time, or nothing for the film's own start or end."""
        blank = 0.0 if end == "from" else self.duration
        seconds = seconds_of(text) if text.strip() else blank
        if seconds is None:
            self._wrong[end] = text
        else:
            self.put(end, seconds)

    def try_first(self) -> None:
        """Five minutes from where people have begun to talk, the titles behind them."""
        self.all()
        self.start = float(int(self.duration * 0.1 / 30) * 30)
        self._until = min(self.duration, self.start + self.TRIED)

    def all(self) -> None:
        """The whole film."""
        self._wrong.clear()
        self.start, self._until = 0.0, self.duration

    def problem(self) -> str:
        """Why there is no such part, or ``""``."""
        if self._wrong:
            return t(
                "Write a time like 12:30 or 1:05:00.",
                "Viết thời gian như 12:30 hoặc 1:05:00.",
            )
        if self._until <= self.start:
            return t(
                "The part ends before it starts.",
                "Đoạn này kết thúc trước khi bắt đầu.",
            )
        return ""

    def payload(self) -> dict[str, Any]:
        """What the page draws; its words but the times are the window's."""
        return {
            "duration": self.duration,
            "start": self.start,
            "end": self._until,
            "from": self._wrong.get("from", clock(self.start, tenths=False)),
            "to": self._wrong.get("to", clock(self._until, tenths=False)),
            "length": clock(self.length, tenths=False),
            "whole": self.whole,
            "wrong": sorted(self._wrong),
            "can_try": self.duration >= self.WORTH_TRYING,
        }


class Estimate:
    """About how many scenes a part gives, and how heavy they are at most.

    With the lines at hand the scenes are cut as they will be; without them it is told by the
    length, from what whole films gave.

    Args:
        part: The part.
        talk: Whether it is a podcast.
        lines: The film's lines, or None: not known yet.
    """

    #: MB a minute of film kept, at most, for each picture (ADR-151).
    WEIGHTS: ClassVar[dict[str, float]] = {SMALL: 2.0, CLEAR: 3.0, SOUND: 0.3}
    #: How much of a film is kept, at most: the rest has no dialogue.
    KEPT: ClassVar[float] = 0.75
    #: Seconds of film, and of a podcast, that give one scene.
    EACH: ClassVar[tuple[float, float]] = (55.0, 45.0)

    def __init__(
        self, part: FilmPart, *, talk: bool, lines: Optional[Sequence[FilmLine]] = None
    ) -> None:
        self._talk = talk
        if lines is None:
            self.scenes = max(1, round(part.length / self.EACH[talk]))
            # A podcast is talk from end to end.
            self._minutes = part.length / 60 * (1.0 if talk else self.KEPT)
            return
        until = part.duration if part.end is None else part.end
        inside = [x for x in lines if part.start <= x.start and x.end <= until]
        cutter = SceneCutter.of_talk() if talk else SceneCutter()
        cut = cutter.cut(inside, until)
        self.scenes = len(cut)
        self._minutes = sum(scene.length for scene in cut) / 60

    def megabytes(self, picture: str) -> int:
        """What the clips weigh at most with ``picture``, in MB."""
        weight = self.WEIGHTS[SOUND if self._talk else picture]
        return max(1, round(self._minutes * weight))
