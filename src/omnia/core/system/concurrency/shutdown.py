"""Long background work that must stop when the profile closes (:class:`ShutdownRegistry`).

Anki does not finish closing a profile until every operation on its background executors has
returned: ``AnkiQt.unloadProfile`` outlives the ``profile_will_close`` hook, and
``concurrent.futures`` joins the executors' workers at interpreter exit. An op that loops over
provider calls with nothing telling it to stop therefore holds Anki open for as long as the
provider takes — minutes, or, for a pass over thousands of notes whose every collection read now
fails, hours.

So a long op says how it is stopped, and the profile close stops them all in one place:

* :meth:`ShutdownRegistry.scope` hands an op a :class:`StopSignal` for as long as it runs; the
  op checks it at its safe points (between notes, between downloads, between pieces of an
  answer), so a close costs it at most the one network round trip already in flight;
* :meth:`ShutdownRegistry.register` takes any stop callable (a tracker's ``cancel``, a worker's
  ``stop``) for work that already has one;
* :meth:`ShutdownRegistry.cancel_all` runs on ``profile_will_close`` (``omnia._teardown``) and
  :attr:`ShutdownRegistry.closing` stays true until the next profile opens, so work that starts,
  or asks, during the close is refused at once rather than started.

Pure: no ``aqt``/``anki`` import, no threads of its own.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from omnia.core.components.logs import get_logger

logger = get_logger("concurrency")


class StopSignal:
    """A stop request an op polls at its safe points. Thread-safe; set once, never cleared."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        """Ask the op to stop at its next safe point."""
        self._event.set()

    @property
    def cancelled(self) -> bool:
        """Whether a stop was asked for."""
        return self._event.is_set()


class ShutdownRegistry:
    """The stops of every long op now running, called together when the profile closes."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stops: set[Callable[[], None]] = set()
        self._closing = False

    @property
    def closing(self) -> bool:
        """Whether the profile is closing (from :meth:`cancel_all` until :meth:`reopen`)."""
        with self._lock:
            return self._closing

    def register(self, stop: Callable[[], None]) -> None:
        """Call ``stop`` when the profile closes (at once, if it is already closing).

        Idempotent; ``stop`` must be hashable (a bound method or a function is).
        """
        with self._lock:
            closing = self._closing
            if not closing:
                self._stops.add(stop)
        if closing:
            self._call(stop)

    def unregister(self, stop: Callable[[], None]) -> None:
        """Forget ``stop`` (its op is over). A stop never registered is ignored."""
        with self._lock:
            self._stops.discard(stop)

    @contextmanager
    def scope(self) -> Iterator[StopSignal]:
        """A :class:`StopSignal` registered for as long as the ``with`` block runs."""
        signal = StopSignal()
        self.register(signal.cancel)
        try:
            yield signal
        finally:
            self.unregister(signal.cancel)

    def cancel_all(self) -> None:
        """Mark the profile closing and call every registered stop (``profile_will_close``)."""
        with self._lock:
            self._closing = True
            stops, self._stops = list(self._stops), set()
        for stop in stops:
            self._call(stop)

    def reopen(self) -> None:
        """A profile is open again (``profile_did_open``): new work may start."""
        with self._lock:
            self._closing = False

    @staticmethod
    def _call(stop: Callable[[], None]) -> None:
        try:
            stop()
        except Exception:  # one op's stop must not keep the others running
            logger.exception("concurrency: stopping a background op failed")


#: The one registry for the whole add-on, run by ``omnia._teardown`` on profile close.
SHUTDOWN = ShutdownRegistry()
