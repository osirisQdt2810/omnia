"""Waiting for CodeRabbit's review of the head commit, for a bounded time (:class:`CodeRabbitPoller`).

Every :attr:`~CodeRabbitPoller.interval` seconds the poller reads the PR's reviews, inline
comments and issue comments until :class:`CodeRabbitReading` decides. While the head has no
review it asks for a full one, once (:class:`FullReviewRequest`). It falls through when nothing
arrives in :attr:`~CodeRabbitPoller.timeout` seconds or the API fails.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Protocol

from scripts.ci.review_gate.coderabbit.reading import CodeRabbitReading, Item
from scripts.ci.review_gate.coderabbit.request import FullReviewRequest
from scripts.ci.review_gate.outcome import Outcome
from scripts.ci.review_gate.pull_request import ApiError


class PullRequestReader(Protocol):
    """What the poller reads of one PR, and how it comments; each call may raise :class:`ApiError`."""

    def reviews(self) -> list[Item]: ...

    def review_comments(self) -> list[Item]: ...

    def issue_comments(self) -> list[Item]: ...

    def post_comment(self, body: str) -> None: ...


class CodeRabbitPoller:
    """Polls one PR until CodeRabbit answers for ``head``, or gives up."""

    def __init__(
        self,
        api: PullRequestReader,
        head: str,
        timeout: float = 20 * 60,
        interval: float = 30,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._api = api
        self._head = head
        self._request = FullReviewRequest(head)
        self.timeout = timeout
        self.interval = interval
        self._clock = clock
        self._sleep = sleep
        self._now = now

    def __call__(self) -> Outcome:
        """Return CodeRabbit's verdict for the head, or a fall-through."""
        since = self._now()
        start = self._clock()
        asked = False
        while True:
            try:
                comments = self._api.issue_comments()
                reading = CodeRabbitReading(
                    self._head,
                    self._api.reviews(),
                    self._api.review_comments(),
                    comments,
                    since,
                )
                outcome = reading.judge()
                if outcome is not None:
                    return outcome
                waited = self._clock() - start
                if not (asked or self._request.posted(comments)) and (
                    reading.reviewed_before() or waited >= FullReviewRequest.GRACE
                ):
                    self._api.post_comment(self._request.body())
                    asked = True
            except ApiError as error:
                return Outcome.fall_through(f"GitHub API error: {error}")
            if waited >= self.timeout:
                minutes = round(self.timeout / 60)
                return Outcome.fall_through(
                    f"no CodeRabbit review of {self._head[:7]} within {minutes} min"
                )
            self._sleep(self.interval)
