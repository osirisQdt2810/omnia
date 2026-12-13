"""Waiting for CodeRabbit's review of the head commit, for a bounded time (:class:`CodeRabbitPoller`).

Every :attr:`~CodeRabbitPoller.interval` seconds the poller reads the head's check runs, the PR's
reviews, issue comments and review threads until :class:`CodeRabbitReading` decides. It never
posts anything. With no CodeRabbit activity on the head for :attr:`~CodeRabbitPoller.idle`
seconds, or on an API error, CodeRabbit is unavailable: the gate falls through. Once CodeRabbit
is seen reviewing, it gets :attr:`~CodeRabbitPoller.busy` seconds from then (never past
:attr:`~CodeRabbitPoller.cap`); a review still running then counts as unavailable (its result is ignored), never a reason to
merge unreviewed.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Protocol

from review_gate.coderabbit.reading import CodeRabbitReading, Item
from review_gate.outcome import BLOCKING, Outcome
from review_gate.pull_request import ApiError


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
        busy: float = 20 * 60,
        cap: float = 21 * 60,
        interval: float = 20,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._api = api
        self._head = head
        self.idle = idle
        self.busy = busy
        #: The whole wait never runs past this, so the job (20 minutes) can always report.
        self.cap = cap
        self.interval = interval
        self._clock = clock
        self._sleep = sleep
        self._now = now

    def __call__(self) -> Outcome:
        """Return CodeRabbit's verdict for the head, or a fall-through."""
        since = self._now()
        start = self._clock()
        active: float | None = None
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
                return self._outage(f"GitHub API error: {error}")
            outcome = reading.judge()
            if outcome is not None:
                return outcome
            waited = self._clock() - start
            if active is None and reading.in_progress():
                active = waited
            if active is None and waited >= self.cap and self.cap < self.idle:
                # The cap came first: CodeRabbit was not proven unavailable, so fail closed.
                return Outcome(
                    BLOCKING,
                    f"no CodeRabbit activity on {self._head[:7]} before the gate's"
                    f" {round(self.cap / 60)}-minute cap; re-run the gate",
                )
            if active is None and waited >= self.idle:
                minutes = round(self.idle / 60)
                return reading.unavailable(
                    f"no CodeRabbit activity on {self._head[:7]} in {minutes} min"
                )
            if active is not None and waited >= min(active + self.busy, self.cap):
                # A review that outlives its budget is treated as unavailable: its result is
                # ignored and the chain moves on, but open findings from earlier reviews still block.
                return reading.unavailable(
                    f"CodeRabbit was still reviewing {self._head[:7]} after"
                    f" {round(min(self.busy, self.cap - active) / 60)} min; its result is ignored"
                )
            if active is not None:
                deadline = min(active + self.busy, self.cap)
            else:
                deadline = min(self.idle, self.cap)
            self._sleep(max(0.0, min(self.interval, deadline - waited)))

    def _outage(self, why: str) -> Outcome:
        """Fall through on an outage only when no blocking finding can be open.

        The threads and reviews are read on their own: an open Critical/Major thread or
        review-body finding still blocks, and findings that cannot be read keep the gate
        blocking (fail closed).
        """
        try:
            threads = self._api.review_threads()
            reviews = self._api.reviews()
        except ApiError as error:
            return Outcome(
                BLOCKING,
                f"{why}; open CodeRabbit findings could not be checked ({error}),"
                " so the gate stays blocking",
            )
        return CodeRabbitReading(
            self._head, [], reviews, [], threads, self._now()
        ).unavailable(f"no review: {why}")
