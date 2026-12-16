"""How quickly the learner started to answer (pure).

The latency is the time from the moment listening starts (hands-free: the end of the card's own
audio plus "Start listening after") to the first sound of the answer. Up to a grace period
(``grace_s``, 2 s by default: the flip and reading the card), the factor is 1.0; from there it
falls in a straight line to ``slow_floor`` at ``wait_s``, the learner's own "Wait for you to
speak", where listening gives up::

    factor = 1 − (1 − floor) · clamp((latency − grace) / (wait − grace), 0, 1)

An answer with several key phrases gets ``grace_per_extra_phrase_s`` more grace for each phrase
beyond the first (0: one fixed grace). An unknown latency (Manual mode, where the press itself
starts the recording) is 1.0.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Optional

GRACE_S = 2.0
GRACE_PER_EXTRA_PHRASE_S = 0.5
SLOW_FLOOR = 0.75
#: "Wait for you to speak" by default (the Recording setting).
WAIT_S = 6.0


class SpeedFactor:
    """The speed factor.

    Args:
        grace_s: Seconds within which an answer is never slow.
        slow_floor: The factor of an answer started at ``wait_s`` or later, 0..1.
        grace_per_extra_phrase_s: Grace added per key phrase beyond the first.
        wait_s: Seconds after which listening gives up ("Wait for you to speak").
    """

    def __init__(
        self,
        grace_s: float = GRACE_S,
        slow_floor: float = SLOW_FLOOR,
        grace_per_extra_phrase_s: float = GRACE_PER_EXTRA_PHRASE_S,
        wait_s: float = WAIT_S,
    ) -> None:
        self._grace = max(0.0, grace_s)
        self._floor = max(0.0, min(1.0, slow_floor))
        self._per_phrase = max(0.0, grace_per_extra_phrase_s)
        self._wait = max(0.0, wait_s)

    def grace(self, phrases: int = 1) -> float:
        """The grace for an answer with ``phrases`` key phrases, in seconds."""
        return self._grace + self._per_phrase * max(phrases - 1, 0)

    def value(self, latency_s: Optional[float], phrases: int = 1) -> float:
        """The factor for ``latency_s`` seconds (None: not measured, 1.0)."""
        grace = self.grace(phrases)
        if latency_s is None or latency_s <= grace:
            return 1.0
        # A wait at or within the grace is a step: slow as soon as the grace is over.
        span = self._wait - grace
        share = 1.0 if span <= 0 else min(1.0, (latency_s - grace) / span)
        return 1.0 - (1.0 - self._floor) * share
