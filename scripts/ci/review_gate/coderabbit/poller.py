"""Waiting for CodeRabbit's review of the head commit, for a bounded time (:class:`CodeRabbitPoller`).

Every :attr:`~CodeRabbitPoller.interval` seconds the poller reads the head's check runs, the PR's
reviews, issue comments and review threads until :class:`CodeRabbitReading` decides. It never
posts anything. It gives up (falls through) after :attr:`~CodeRabbitPoller.idle` seconds with no
CodeRabbit activity on the head, or :attr:`~CodeRabbitPoller.busy` seconds once CodeRabbit is
seen reviewing it, and at once on an API error.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Protocol

from scripts.ci.review_gate.coderabbit.reading import CodeRabbitReading, Item
from scripts.ci.review_gate.outcome import Outcome
from scripts.ci.review_gate.pull_request import ApiError


class PullRequestReader(Protocol):
    """What the poller reads of one PR; each call may raise :class:`ApiError`."""

    def check_runs(self, sha: str) -> list[Item]: ...

    def reviews(self) -> list[Item]: ...

    def issue_comments(self) -> list[Item]: ...

    def review_threads(self) -> list[Item]: ...


class CodeRabbitPoller:
    """Polls one PR until CodeRabbit answers for ``head``, or gives up."""

    def __init__(
        self,
        api: PullRequestReader,
        head: str,
        idle: float = 8 * 60,
        busy: float = 12 * 60,
        interval: float = 20,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._api = api
        self._head = head
        self.idle = idle
        self.busy = busy
        self.interval = interval
        self._clock = clock
        self._sleep = sleep
        self._now = now

    def __call__(self) -> Outcome:
        """Return CodeRabbit's verdict for the head, or a fall-through."""
        since = self._now()
        start = self._clock()
        seen_busy = False
        while True:
            try:
                reading = CodeRabbitReading(
                    self._head,
                    self._api.check_runs(self._head),
                    self._api.reviews(),
                    self._api.issue_comments(),
                    self._api.review_threads(),
                    since,
                )
            except ApiError as error:
                return Outcome.fall_through(f"no review: GitHub API error: {error}")
            outcome = reading.judge()
            if outcome is not None:
                return outcome
            seen_busy = seen_busy or reading.in_progress()
            limit = self.busy if seen_busy else self.idle
            if self._clock() - start >= limit:
                state = "still in progress" if seen_busy else "no CodeRabbit activity"
                minutes = round(limit / 60)
                return Outcome.fall_through(
                    f"no review: {state} on {self._head[:7]} after {minutes} min"
                )
            self._sleep(self.interval)
