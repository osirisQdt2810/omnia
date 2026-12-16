"""The ``coderabbit`` chain entry (:class:`CodeRabbitSource`): CodeRabbit's review of the head.

A hosted bot: CodeRabbit reviews on its own; the source never posts, it waits for that review
for a bounded time and reads it (**fetch**: the poll below, ending in a decided
:class:`CodeRabbitReading`; **parse**: its open findings; **conclude**: the reading's verdict).

Every :attr:`~CodeRabbitSource.interval` seconds the poller reads the head's check runs, the PR's
reviews, issue comments and review threads until :class:`CodeRabbitReading` decides. It never
posts anything. With no CodeRabbit activity on the head for :attr:`~CodeRabbitSource.idle`
seconds, or on an API error, CodeRabbit is unavailable: the gate falls through. Once CodeRabbit
is seen reviewing, it gets :attr:`~CodeRabbitSource.busy` seconds from then (never past
:attr:`~CodeRabbitSource.cap`); a review still running then counts as unavailable (its result is ignored), never a reason to
merge unreviewed.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from typing import Any, ClassVar, Protocol

from review_gate.findings.finding import RawFinding
from review_gate.pull_request import ApiError
from review_gate.sources.base import Decided, SourceContext
from review_gate.sources.hosted.base import HostedBotSource
from review_gate.sources.hosted.coderabbit.reading import CodeRabbitReading, Item
from review_gate.sources.registry import register
from review_gate.verdict.outcome import BLOCKING, Outcome


class PullRequestReader(Protocol):
    """What the poller reads of one PR; each call may raise :class:`ApiError`."""

    def check_runs(self, sha: str) -> list[Item]: ...

    def reviews(self) -> list[Item]: ...

    def issue_comments(self) -> list[Item]: ...

    def review_threads(self) -> list[Item]: ...


@register
class CodeRabbitSource(HostedBotSource):
    """Polls one PR until CodeRabbit answers for ``head``, or gives up."""

    NAME = "coderabbit"
    LABEL = "CodeRabbit"
    LOGINS = frozenset({"coderabbitai", "coderabbitai[bot]"})
    SEVERITIES: ClassVar[Mapping[str, str]] = {
        "critical": "Critical",
        "major": "Major",
        "minor": "Minor",
        "trivial": "Trivial",
        "nitpick": "Trivial",
    }

    @classmethod
    def build(cls, context: SourceContext) -> CodeRabbitSource:
        """CodeRabbit's entry with the run's timings, clock and sleep."""
        timings = cls.timings(context)
        return cls(
            context.api,
            context.head,
            idle=timings["idle"],
            busy=timings["busy"],
            cap=timings["cap"],
            interval=timings["interval"],
            clock=cls.clock_of(context),
            sleep=cls.sleep_of(context),
        )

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

    def fetch(self) -> CodeRabbitReading:
        """Poll until a reading decides; the waits that run out end the entry
        (:class:`Decided`)."""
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
                raise Decided(self._outage(f"GitHub API error: {error}")) from error
            if reading.judge() is not None:
                return reading
            waited = self._clock() - start
            if active is None and reading.in_progress():
                active = waited
            if active is None and waited >= self.cap and self.cap < self.idle:
                # The cap came first: CodeRabbit was not proven unavailable, so fail closed.
                raise Decided(
                    Outcome(
                        BLOCKING,
                        f"no CodeRabbit activity on {self._head[:7]} before the gate's"
                        f" {round(self.cap / 60)}-minute cap; re-run the gate",
                    )
                )
            if active is None and waited >= self.idle:
                minutes = round(self.idle / 60)
                raise Decided(
                    reading.unavailable(
                        f"no CodeRabbit activity on {self._head[:7]} in {minutes} min"
                    )
                )
            if active is not None and waited >= min(active + self.busy, self.cap):
                # A review that outlives its budget is treated as unavailable: its result is
                # ignored and the chain moves on, but open findings from earlier reviews still block.
                raise Decided(
                    reading.unavailable(
                        f"CodeRabbit was still reviewing {self._head[:7]} after"
                        f" {round(min(self.busy, self.cap - active) / 60)} min; its result"
                        " is ignored"
                    )
                )
            if active is not None:
                deadline = min(active + self.busy, self.cap)
            else:
                deadline = min(self.idle, self.cap)
            self._sleep(max(0.0, min(self.interval, deadline - waited)))

    def parse(self, raw: Any) -> list[RawFinding]:
        """The reading's open Critical/Major findings, as raw findings."""
        found = []
        for finding in raw.open_findings():
            path, _, line = finding.where.partition(":")
            number = line.split(" ", 1)[0]
            found.append(
                RawFinding(
                    path,
                    int(number) if number.isdigit() else 0,
                    finding.severity,
                    finding.title,
                    "",
                    url=finding.url,
                )
            )
        return found

    def conclude(self, raw: Any, findings: list[RawFinding]) -> Outcome:
        """The reading's verdict (its threads and review bodies decide)."""
        outcome = raw.judge()
        assert outcome is not None  # fetch returns only a decided reading
        return outcome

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
