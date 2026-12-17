"""When listening for "done" has heard no speech for too long (pure).

The answer side listens until it hears "done", taking one short take after another; a learner
who walked away would keep the microphone open for ever. :class:`IdleWatch` keeps the time of
the last speech (or of the start), on a clock it is handed, and says when the scope's "Stop
after no speech for" has passed with none: listening then pauses until a press.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import time
from collections.abc import Callable


class IdleWatch:
    """The time since speech was last heard while listening for "done".

    Args:
        clock: Seconds, monotonic (``time.monotonic`` by default; tests hand their own).
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._since = clock()

    def heard(self) -> None:
        """Speech was heard now (or listening starts afresh): the wait starts again."""
        self._since = self._clock()

    def expired(self, limit_ms: int) -> bool:
        """Whether no speech has been heard for ``limit_ms`` or longer."""
        return (self._clock() - self._since) * 1000 >= limit_ms
