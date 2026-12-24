"""When Study Path sweeps: one at a time, debounced after answers (:class:`PathRunner`).

* Once, :data:`FIRST_SWEEP_DELAY_MS` after the feature starts (after Memory Stages' own first
  sweep: collection ops run in order, so the two never interleave on a fresh start).
* After an answer on a learn or practice card, :data:`DEBOUNCE_MS` after the LAST of a run of
  answers: a full sweep is cheap, but not worth running per card while the learner reviews.
  The answer's undo step is kept, so the sweep's writes join it while it is still on top.
* At once on demand: leaving the reviewer, after a sync, a new day, the map's Re-check.

A request while a sweep runs is not dropped: one more full sweep follows, joining only the
latest answer. Every timer carries a generation number, so one armed before :meth:`close`
(the feature stopping) or before a newer request does nothing when it fires.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any, Optional, Protocol

from omnia.core.system import anki_compat

#: The quiet time after the last answer before a sweep runs.
DEBOUNCE_MS = 20_000
#: The first sweep after the feature starts.
FIRST_SWEEP_DELAY_MS = 2_500


class Job(Protocol):
    """One sweep, run inside a collection op (:class:`~.round.SweepRound`: every path's;
    :class:`~.job.SweepJob`: one path's)."""

    def run(self, col: Any, join_step: Optional[int] = None) -> Any:
        """Sweep; return the ``OpChanges``."""
        ...


class PathRunner:
    """Runs sweeps one at a time on the collection thread.

    Args:
        make_job: Builds a job from the CURRENT settings and budgets.
        on_done: Main-thread callback with each finished job.
        log: Where the one line per sweep goes.
    """

    def __init__(
        self,
        make_job: Callable[[], Job],
        on_done: Callable[[Any], None],
        log: logging.Logger,
    ) -> None:
        self._make_job = make_job
        self._on_done = on_done
        self._log = log
        self._generation = 0
        self._running = False
        self._pending = False
        self._pending_step: Optional[int] = None
        self._pending_initiator: Any = None
        self._closed = False

    @property
    def running(self) -> bool:
        """A sweep is on the collection thread now."""
        return self._running

    def arm_first(self) -> None:
        """The first sweep, after the main window has settled."""
        generation = self._bump()
        anki_compat.single_shot(
            FIRST_SWEEP_DELAY_MS, lambda: self._fire(generation, None, None)
        )

    def request_soon(self, join_step: Optional[int], initiator: Any = None) -> None:
        """A sweep after the answers stop (each answer restarts the wait)."""
        generation = self._bump()
        anki_compat.single_shot(
            DEBOUNCE_MS, lambda: self._fire(generation, join_step, initiator)
        )

    def request_now(self, initiator: Any = None) -> None:
        """A sweep now (or right after the running one); a pending wait is dropped."""
        if self._closed:
            return
        self._bump()
        self._start(None, initiator)

    def close(self) -> None:
        """Start nothing more; armed timers do nothing when they fire."""
        self._closed = True
        self._bump()
        self._pending = False

    def _bump(self) -> int:
        self._generation += 1
        return self._generation

    def _fire(self, generation: int, join_step: Optional[int], initiator: Any) -> None:
        if self._closed or generation != self._generation:
            return
        self._start(join_step, initiator)

    def _start(self, join_step: Optional[int], initiator: Any) -> None:
        if self._running:
            self._pending = True
            self._pending_step = join_step
            self._pending_initiator = initiator
            return
        self._running = True
        job = self._make_job()
        anki_compat.run_collection_op(
            lambda col: job.run(col, join_step),
            on_success=lambda _changes: self._finished(job),
            on_failure=self._failed,
            initiator=initiator,
        )

    def _finished(self, job: Any) -> None:
        summary = getattr(getattr(job, "plan", None), "summary", None)
        if callable(summary):
            self._log.info("study_path: swept: %s", summary())
        if not self._closed:
            self._on_done(job)
        self._next()

    def _failed(self, exc: Exception) -> None:
        # A background sweep is never worth a modal dialog in the middle of a review; the next
        # trigger (an answer, a sync, the next start) simply tries again.
        self._log.error("study_path: sweep failed: %s", exc, exc_info=exc)
        self._next()

    def _next(self) -> None:
        self._running = False
        if self._closed or not self._pending:
            return
        self._pending = False
        step, self._pending_step = self._pending_step, None
        initiator, self._pending_initiator = self._pending_initiator, None
        self._start(step, initiator)
