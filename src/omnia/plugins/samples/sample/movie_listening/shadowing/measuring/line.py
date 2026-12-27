"""A line of a film as the card asks it to be said (:class:`SpokenLine`, pure)."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

#: The most words a line has here: a subtitle's is a dozen.
_MOST = 80


@dataclass(frozen=True)
class SpokenLine:
    """A line, in seconds as the learner heard it.

    Attributes:
        words: Its words, as the card shows them.
        starts: When each begins, from the line's start; empty when nobody timed them.
        length: How long the original takes.
    """

    words: tuple[str, ...]
    starts: tuple[float, ...] = ()
    length: float = 0.0

    _STOP: ClassVar[re.Pattern[str]] = re.compile(
        r"[.,;:?!…\u2014][\"'\u201d\u2019)]*$"
    )

    @classmethod
    def of(cls, data: object) -> Optional[SpokenLine]:
        """The line the page sends: ``{words, starts, start, end, speed}``, times in the clip's
        own seconds, ``starts`` empty when they are a guess; None: that is no line."""
        if not isinstance(data, Mapping):
            return None
        words = data.get("words")
        if not isinstance(words, list) or not 0 < len(words) <= _MOST:
            return None
        start, end = cls._number(data.get("start")), cls._number(data.get("end"))
        speed = cls._number(data.get("speed")) or 1.0
        times = data.get("starts")
        starts = [cls._number(at) for at in times] if isinstance(times, list) else []
        timed = len(starts) == len(words) and starts == sorted(starts)
        return cls(
            tuple(str(word) for word in words),
            tuple((at - start) / speed for at in starts) if timed else (),
            max(0.0, end - start) / speed,
        )

    @staticmethod
    def _number(value: Any) -> float:
        good = isinstance(value, (int, float)) and math.isfinite(value) and value >= 0
        return float(value) if good else 0.0

    @property
    def text(self) -> str:
        """The line."""
        return " ".join(self.words)

    def bare(self, i: int) -> str:
        """Word ``i`` without the marks around it."""
        return re.sub(r"^[^\w]+|[^\w]+$", "", self.words[i])

    def stops_after(self, i: int) -> bool:
        """Whether anybody may stop after word ``i``: a comma or a full stop follows it."""
        return bool(self._STOP.search(self.words[i]))
