"""The ``claude`` chain entry (:class:`ClaudeSource`): the Claude review jobs decide.

They run in the reusable workflow only when ``REVIEW_CHAIN`` names ``claude`` and post their
own review; the gate defers to them (DEFERRED) and the verdict job reads their result.
"""

from __future__ import annotations

from typing import Any

from review_gate.findings.finding import RawFinding
from review_gate.sources.hosted.base import HostedBotSource
from review_gate.sources.registry import register
from review_gate.verdict.outcome import DEFERRED, Outcome


@register
class ClaudeSource(HostedBotSource):
    """The Claude review: hosted, triggered by the workflow itself."""

    NAME = "claude"
    LABEL = "Claude"
    LOGINS = frozenset({"claude", "claude[bot]"})

    def fetch(self) -> Any:
        return None

    def parse(self, raw: Any) -> list[RawFinding]:
        return []

    def conclude(self, raw: Any, findings: list[RawFinding]) -> Outcome:
        return Outcome(DEFERRED, "the Claude review jobs decide")
