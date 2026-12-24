"""Which part was weakest last time: :class:`WeakParts`, kept in the card's custom data.

With "Remember weak parts" on, each answer leaves the parts' last scores on the card (custom data
key :data:`KEY`, tenths: ``"10,8,0,9"``; ``-`` for a part not scored), written with the review so
an Undo takes them back. The next showing asks the part that scored lowest, under ✓, one form
easier. A card whose parts changed since (another count) remembers nothing.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

#: The card custom-data key (Anki allows a few bytes per key; this one is never renamed).
KEY = "stp"
#: A part that scored this high is not weak.
WEAK_BELOW = 0.8
_UNSCORED = "-"


class WeakParts:
    """Reads and writes the parts' last scores."""

    @staticmethod
    def encode(scores: Sequence[Optional[float]]) -> str:
        """``[1.0, 0.8, None]`` → ``"10,8,-"``."""
        return ",".join(
            _UNSCORED if s is None else str(round(max(0.0, min(1.0, s)) * 10))
            for s in scores
        )

    @staticmethod
    def decode(value: Any) -> tuple[Optional[float], ...]:
        """The scores ``value`` holds; ``()`` for anything else."""
        if not isinstance(value, str) or not value:
            return ()
        scores: list[Optional[float]] = []
        for item in value.split(","):
            if item == _UNSCORED:
                scores.append(None)
                continue
            try:
                tenths = int(item)
            except ValueError:
                return ()
            if not 0 <= tenths <= 10:
                return ()
            scores.append(tenths / 10)
        return tuple(scores)

    @classmethod
    def weakest(cls, custom_data: Mapping[str, Any], count: int) -> Optional[int]:
        """The part to ask one form easier: the lowest last score under :data:`WEAK_BELOW`
        (the first of equals), for a card with ``count`` parts; None when none is weak.
        """
        scores = cls.decode(custom_data.get(KEY))
        if len(scores) != count:
            return None
        weak = [
            (s, k) for k, s in enumerate(scores) if s is not None and s < WEAK_BELOW
        ]
        return min(weak)[1] if weak else None
