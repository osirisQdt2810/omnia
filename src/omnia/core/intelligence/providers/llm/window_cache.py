"""Each model's context window, read once per process (:class:`WindowCache`).

A model's window does not change while Omnia runs (a server restarted with another context is
the exception, and a restart of Anki reads it again), so a provider reads it from its server
once and every later question uses what it read. The hub rebuilds providers on every config
reload, so the cache lives beside them, not on an instance: :data:`CONTEXT_WINDOWS`, the one
shared by every provider (the same reason the runtime wakers are one registry).

A read that could not reach the server (it is starting, or the network dropped) is not kept
for the process: it answers "unknown" and is tried again after
:attr:`WindowCache.retry_after_s`. A server that answered without saying its window IS kept:
asking again would only get the same answer.

Pure: stdlib only.
"""

from __future__ import annotations

import math
import threading
import time
from collections.abc import Callable, Hashable
from typing import Any, Optional

from omnia.core.intelligence.providers.llm.context_window import ContextWindow

#: Seconds each request of a window read may take: it is best effort, before an answer.
WINDOW_READ_TIMEOUT_S = 5.0


class WindowCache:
    """Context windows by ``(provider, model)`` key (see the module docstring).

    Args:
        retry_after_s: How long a read that could not reach its server is remembered.
        clock: Seconds, monotonic.
    """

    def __init__(
        self,
        *,
        retry_after_s: float = 300.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.retry_after_s = retry_after_s
        self._clock = clock
        # The Assistant reads on its worker thread, a feature on its own: one lock for both.
        self._lock = threading.Lock()
        self._windows: dict[Hashable, tuple[ContextWindow, float]] = {}

    def get(
        self, key: Hashable, read: Callable[[], Optional[ContextWindow]]
    ) -> ContextWindow:
        """The window kept under ``key``, read with ``read`` when there is none yet.

        ``read`` returns None when it could not reach the server. It runs outside the lock (it
        is a network call): two first reads at once both ask, and either answer is kept.
        """
        now = self._clock()
        with self._lock:
            kept = self._windows.get(key)
        if kept is not None and now < kept[1]:
            return kept[0]
        window, until = read(), math.inf
        if window is None:
            window, until = ContextWindow(), now + self.retry_after_s
        with self._lock:
            self._windows[key] = (window, until)
        return window

    @staticmethod
    # Any: an ``HttpClient``, or a test's duck-typed fake of one.
    def bounded(http: Any) -> Any:
        """``http`` with each call bounded by :data:`WINDOW_READ_TIMEOUT_S`, for a read.

        A duck-typed client without ``with_timeout`` (a test's fake) is used as it is.
        """
        bound = getattr(http, "with_timeout", None)
        return bound(WINDOW_READ_TIMEOUT_S) if callable(bound) else http


#: The process's windows, shared by every provider (see the module docstring).
CONTEXT_WINDOWS = WindowCache()
