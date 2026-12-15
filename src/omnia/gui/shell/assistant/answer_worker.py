"""One answer on a thread of its own, its events posted back to the main thread in batches.

The Assistant's answer streams for 10–20 s on a CPU model. A ``QueryOp`` would hold Anki's
background-op count for as long, which pauses the Browser's table (ADR-045), so each answer runs
on a daemon thread of its own, like Voice Answer's listener and the omnia-infer installer.

* **Batches.** Pieces of text are gathered and posted at most every :attr:`AnswerWorker.BATCH_MS`
  (80 ms): a model writes a token every few milliseconds, and a webview repaint per token is
  what makes a page stutter.
* **Stop.** A flag the service checks between pieces; the stream is closed on the worker
  thread that iterates it, never from the UI thread (closing a running generator from another
  thread raises ``ValueError``). Until the next piece arrives the worker may still be waiting
  on the network: the request is dropped at once all the same, so a late event of it is never
  shown.
* **One request at a time**, each with an id; an event carries its id, and only the current
  request's reach the page.
* **A profile close stops it** like the Stop button
  (:data:`~omnia.core.system.concurrency.shutdown.SHUTDOWN`): the stream closes at its next
  piece, so no model keeps answering into a profile that is gone.

Pure: the thread and the main-thread post are injected (tests run it inline).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterator
from typing import Any, ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant import AssistantReply, Chunk, Final, ReplyKind
from omnia.core.system.concurrency.shutdown import SHUTDOWN

logger = get_logger("assistant")

#: Runs one answer: ``run(stop)`` yields the service's events; ``stop()`` is True once stopped.
AnswerRun = Callable[[Callable[[], bool]], Iterator[Any]]


def _spawn_daemon(work: Callable[[], None]) -> None:
    threading.Thread(target=work, name="omnia-assistant-answer", daemon=True).start()


class AnswerWorker:
    """Runs one answer at a time off the main thread (see the module docstring).

    Args:
        post: Runs a callback on the main thread (from the worker).
        spawn: Starts the worker; a daemon thread by default.
        clock: Seconds, monotonic (the batching interval).
    """

    BATCH_MS: ClassVar[int] = 80

    def __init__(
        self,
        post: Callable[[Callable[[], None]], None],
        *,
        spawn: Callable[[Callable[[], None]], None] = _spawn_daemon,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._post = post
        self._spawn = spawn
        self._clock = clock
        self._request = 0
        self._stop: Optional[threading.Event] = None
        self._busy = False

    @property
    def busy(self) -> bool:
        """Whether a request is in progress (and not stopped)."""
        return self._busy

    @property
    def request(self) -> int:
        """The current request's id (0 before the first)."""
        return self._request

    def ask(self, run: AnswerRun, push: Callable[[int, Any], None]) -> int:
        """Start ``run`` on its own thread; its events reach ``push(request, event)``.

        Returns:
            The request's id.
        """
        self.stop()
        self._request += 1
        request = self._request
        stop = threading.Event()
        self._stop = stop
        self._busy = True
        SHUTDOWN.register(self.stop)
        if stop.is_set():
            return request  # the profile is closing: registering stopped it, so nothing runs

        def deliver(event: Any) -> None:
            def on_main() -> None:
                if request != self._request:
                    return
                if isinstance(event, Final):
                    self._busy = False
                    SHUTDOWN.unregister(self.stop)
                push(request, event)

            self._post(on_main)

        self._spawn(lambda: self._work(run, stop, deliver))
        return request

    def stop(self) -> None:
        """Stop the current request: its stream closes at its next piece, its events drop."""
        SHUTDOWN.unregister(self.stop)
        if self._stop is not None:
            self._stop.set()
        if self._busy:
            self._request += 1
        self._busy = False

    def _work(
        self,
        run: AnswerRun,
        stop: threading.Event,
        deliver: Callable[[Any], None],
    ) -> None:
        pending = ""
        last = self._clock()
        try:
            for event in run(stop.is_set):
                if isinstance(event, Chunk):
                    pending += event.text
                    now = self._clock()
                    if (now - last) * 1000 >= self.BATCH_MS:
                        deliver(Chunk(pending))
                        pending, last = "", now
                    continue
                if pending:
                    deliver(Chunk(pending))
                    pending = ""
                deliver(event)
            if pending:
                deliver(Chunk(pending))
        # Boundary: a worker thread has no caller to raise to; the pane says it failed.
        except Exception:
            # Its message may name a path; the log keeps it, the pane says it failed.
            logger.exception("assistant: the answer failed")
            deliver(Final(AssistantReply(ReplyKind.FAILED)))
