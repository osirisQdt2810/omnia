"""The one piece of background work a window has under way (:class:`WorkInHand`). Pure.

Each run answers for itself: one that was stopped, or replaced, is no longer the window's, and what
it still says is not listened to.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

#: A callback the work is given.
Heard = Callable[..., None]


@dataclass
class _Run:
    """One run; ``stop`` is what stops it, known once it has started."""

    stop: Optional[threading.Event] = None


class WorkInHand:
    """Starts, stops and listens to one run at a time."""

    def __init__(self) -> None:
        self._run: Optional[_Run] = None

    @property
    def busy(self) -> bool:
        """Whether a run is under way."""
        return self._run is not None

    def begin(self, start: Callable[[Listening], threading.Event]) -> None:
        """Start a run: ``start`` is given what its callbacks are to be wrapped in, and returns
        what stops it."""
        run = self._run = _Run()
        run.stop = start(Listening(self, run))

    def ask_to_stop(self) -> None:
        """Ask the run to stop, and go on listening: what is ready by then is still told."""
        if self._run is not None and self._run.stop is not None:
            self._run.stop.set()

    def stop(self) -> None:
        """Stop the run under way, and listen to it no more."""
        self.ask_to_stop()
        self._run = None


class Listening:
    """Wraps the callbacks of one run."""

    def __init__(self, work: WorkInHand, run: _Run) -> None:
        self._work = work
        self._run = run

    def _heard(self) -> bool:
        return self._work._run is self._run

    def meanwhile(self, told: Heard) -> Heard:
        """``told``, for as long as the run is the window's."""

        def tell(*what: Any) -> None:
            if self._heard():
                told(*what)

        return tell

    def last(self, told: Heard, too_late: Heard = lambda *_what: None) -> Heard:
        """``told``, which ends the run; ``too_late`` when the window stopped listening."""

        def tell(*what: Any) -> None:
            if not self._heard():
                too_late(*what)
                return
            self._work._run = None
            told(*what)

        return tell
