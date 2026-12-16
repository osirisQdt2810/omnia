"""A review bot that reviews and posts itself (:class:`HostedBotSource`).

The gate never posts its findings: it triggers the bot when the bot needs asking, waits for
its review of the head for a bounded time (``idle``, ``busy``, ``cap``, polled every
``interval`` seconds, from the action's ``GATE_*`` timings), then reads its threads and review
bodies. A bot that does not answer in time falls through, unless its earlier Critical/Major
findings are still open.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import ClassVar

from review_gate.sources.base import ReviewSource, SourceContext


class HostedBotSource(ReviewSource):
    """The shared knobs of a hosted bot: its logins and how long to wait for it."""

    #: Its logins: REST (``name[bot]``) and GraphQL (``name``).
    LOGINS: ClassVar[frozenset[str]] = frozenset()
    #: Default waits, in seconds (the action's inputs override them).
    IDLE: ClassVar[float] = 8 * 60
    BUSY: ClassVar[float] = 20 * 60
    CAP: ClassVar[float] = 21 * 60
    INTERVAL: ClassVar[float] = 20

    @classmethod
    def timings(cls, context: SourceContext) -> dict[str, float]:
        """``idle``, ``busy``, ``cap`` and ``interval`` for one run (a poll interval of zero or
        less is the default: polling without a pause would spend the API on nothing)."""
        interval = float(context.env.get("GATE_POLL_SECONDS") or cls.INTERVAL)
        return {
            "idle": context.minutes("GATE_IDLE_MINUTES", cls.IDLE / 60),
            "busy": context.minutes("GATE_BUSY_MINUTES", cls.BUSY / 60),
            "cap": context.minutes("GATE_CAP_MINUTES", cls.CAP / 60),
            "interval": interval if interval > 0 else cls.INTERVAL,
        }

    @classmethod
    def by_bot(cls, login: str) -> bool:
        """Whether ``login`` is this bot."""
        return login in cls.LOGINS

    @staticmethod
    def clock_of(context: SourceContext) -> Callable[[], float]:
        return context.clock or time.monotonic

    @staticmethod
    def sleep_of(context: SourceContext) -> Callable[[float], None]:
        return context.sleep or time.sleep
