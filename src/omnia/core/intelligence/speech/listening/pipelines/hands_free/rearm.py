"""When a hands-free listen may open again by itself (pure).

A surface that listens without a press sometimes listens again on its own: Voice Answer asks a
card again when what was said answers nothing it offers (a few times at most), and listening
for "done" starts a new take after each one that was not "done" (until no speech has been
heard for a while: a learner who walked away must not keep the microphone open for ever).
:class:`Rearm` holds both limits, each optional: how many times, and how long without speech.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Optional


class Rearm:
    """Says whether a listen may open again by itself.

    Args:
        times: How many times it may, at most, between two :meth:`reset` calls (None: any).
        clock: Seconds, monotonic (``time.monotonic`` by default; tests hand their own).
    """

    def __init__(
        self,
        times: Optional[int] = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._times = times
        self._clock = clock
        self._count = 0
        self._since = clock()

    @property
    def count(self) -> int:
        """How many times it has opened again since the last :meth:`reset`."""
        return self._count

    def reset(self) -> None:
        """A fresh start (a new question): the count is cleared and the wait starts again."""
        self._count = 0
        self._since = self._clock()

    def heard(self) -> None:
        """Speech was heard now (or listening starts afresh): the wait starts again."""
        self._since = self._clock()

    def idle(self, limit_ms: int) -> bool:
        """Whether no speech has been heard for ``limit_ms`` or longer."""
        return (self._clock() - self._since) * 1000 >= limit_ms

    def again(self, idle_ms: Optional[int] = None) -> bool:
        """Whether to listen again now, counting it when so: not once the count is used up,
        nor after ``idle_ms`` without speech (when given)."""
        if self._times is not None and self._count >= self._times:
            return False
        if idle_ms is not None and self.idle(idle_ms):
            return False
        self._count += 1
        return True
