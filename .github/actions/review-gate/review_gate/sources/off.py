"""The ``off`` chain entry (:class:`OffSource`): APPROVE without a review."""

from __future__ import annotations

from typing import Any

from review_gate.findings.finding import RawFinding
from review_gate.sources.base import ReviewSource
from review_gate.sources.registry import register
from review_gate.verdict.outcome import APPROVE, Outcome


@register
class OffSource(ReviewSource):
    """Review switched off: the entry approves."""

    NAME = "off"
    LABEL = "Off"

    def fetch(self) -> Any:
        return None

    def parse(self, raw: Any) -> list[RawFinding]:
        return []

    def conclude(self, raw: Any, findings: list[RawFinding]) -> Outcome:
        return Outcome(APPROVE, "review switched off")
