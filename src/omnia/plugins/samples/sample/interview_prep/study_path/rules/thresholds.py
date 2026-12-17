"""When a card is secure, and when enough of a topic's cards are: the learner's thresholds.

Pure: no ``aqt``/``anki`` import.

A learn card is secure once its memory has lasted (FSRS stability at least so many days) and
still holds (its chance of recall at least so much); a practice card the same at its own,
higher bar. "Secure" is asked of Anki's own search (``prop:s`` / ``prop:r``), so the whole
collection is measured in the backend in one query per bar. Without FSRS there is no memory
state to trust: the interval stands in for stability and recall is not tested.

A topic is learned when at least a share of its learn cards are secure; the share is rounded up
in cards (90 % of 20 cards is 18, of 21 is 19).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SecureBar:
    """What makes one card secure.

    Attributes:
        stability_days: FSRS stability at least this (the interval at least this, ceiled,
            without FSRS).
        retrievability: The chance of recall now at least this (0-1; not tested without FSRS).
    """

    stability_days: float
    retrievability: float

    def search(self, scope: str, *, fsrs: bool) -> str:
        """The Anki search for the secure cards within ``scope``."""
        if not fsrs:
            return f"({scope}) prop:ivl>={math.ceil(self.stability_days)}"
        return (
            f"({scope}) prop:s>={self.stability_days:g} "
            f"prop:r>={self.retrievability:g}"
        )


@dataclass(frozen=True)
class PathThresholds:
    """Every threshold of a sweep.

    Attributes:
        learn: The learn cards' secure bar.
        practice: The practice (and mock) cards' secure bar.
        learned_share: The share of a topic's learn cards secure for it to be learned (0-1).
        practiced_share: The same, of its practice cards, for it to be practiced.
    """

    learn: SecureBar
    practice: SecureBar
    learned_share: float
    practiced_share: float

    @staticmethod
    def needed(total: int, share: float) -> int:
        """How many of ``total`` cards make ``share`` (rounded up; never more than all)."""
        # round() first: 0.9 * 20 is 18.000000000000004 in binary, and must not ceil to 19.
        return min(total, math.ceil(round(share * total, 9)))

    @classmethod
    def met(cls, secure: int, total: int, share: float) -> bool:
        """Whether ``secure`` of ``total`` reach ``share`` (never with no cards at all)."""
        return total > 0 and secure >= cls.needed(total, share)

    @classmethod
    def deficit(cls, secure: int, total: int, share: float) -> int:
        """How many more cards must become secure to reach ``share`` (0 once it is)."""
        return max(0, cls.needed(total, share) - secure)
