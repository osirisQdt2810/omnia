"""An answer said again, compared word by word: :class:`WordsSaid`.

As the card's page compares them (``LessonCard.compare``), so what it draws and what grades the
answer agree: case, punctuation and hyphens aside, in order, and extra words cost too.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_JOINED = re.compile("['\u2018\u2019\u02bc]")
_OTHER = re.compile("[^0-9a-z\u00c0-\u024f ]+")


@dataclass(frozen=True)
class WordsSaid:
    """How much of a text was said: ``got`` of ``of`` words (of the longer of the two)."""

    got: int
    of: int

    @property
    def share(self) -> float:
        """The share said, 0..1."""
        return self.got / self.of if self.of else 0.0

    @classmethod
    def compare(cls, key: str, said: str) -> WordsSaid:
        """``said`` against ``key``."""
        wanted, given = cls._words(key), cls._words(said)
        row = [0] * (len(given) + 1)
        for word in wanted:
            before = row
            row = [0]
            for at, other in enumerate(given):
                same = before[at] + 1 if word == other else 0
                row.append(max(same, before[at + 1], row[at]))
        return cls(row[-1], max(len(wanted), len(given)))

    @staticmethod
    def _words(text: str) -> list[str]:
        words = (
            " ".join(_OTHER.sub(" ", _JOINED.sub("", word.lower())).split())
            for word in text.replace("-", "- ").split()
        )
        return [word for word in words if word]
