"""One Cubic review's summary (:class:`CubicReview`): the head it covered and what it lists.

Cubic's review body opens with ``<!-- cubic:review-summary:start -->`` ... ``**N issues
found** across M files`` ... ``<!-- cubic:review-summary:end -->`` and lists each unresolved
issue as ``<violation number="1" location="path:line">P2: text</violation>`` (inside a prompt
block for AI agents). Most have an inline thread too; the source keeps only those that do not.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from review_gate.sources.hosted.cubic.levels import CubicLevel

Item = dict[str, Any]


@dataclass(frozen=True)
class Violation:
    """One ``<violation>`` of a review body."""

    path: str
    line: int
    level: str
    text: str


class CubicReview:
    """A review Cubic posted on the PR."""

    LOGINS = frozenset({"cubic-dev-ai", "cubic-dev-ai[bot]"})
    SUMMARY = re.compile(
        r"<!-- cubic:review-summary:start -->(?P<summary>.*?)<!-- cubic:review-summary:end -->",
        re.DOTALL,
    )
    COUNT = re.compile(r"\*\*(?P<n>\d+|No) issues? found\*\*", re.IGNORECASE)
    VIOLATION = re.compile(
        r'<violation number="\d+" location="(?P<path>[^":]+):(?P<line>\d+)">\s*'
        r"(?P<body>.*?)</violation>",
        re.DOTALL,
    )

    def __init__(self, item: Item) -> None:
        self._item = item
        self.body: str = item.get("body") or ""

    @classmethod
    def of(cls, reviews: Sequence[Item]) -> list[CubicReview]:
        """Cubic's reviews among the PR's, oldest first."""
        return [
            cls(r)
            for r in reviews
            if (r.get("user") or {}).get("login") in cls.LOGINS
            and cls.SUMMARY.search(r.get("body") or "")
        ]

    @property
    def commit(self) -> str:
        """The commit Cubic reviewed."""
        return self._item.get("commit_id") or ""

    @property
    def url(self) -> str:
        return self._item.get("html_url") or ""

    @property
    def summary(self) -> str:
        """``7 issues found across 95 files`` (bold removed)."""
        found = self.SUMMARY.search(self.body)
        return " ".join(found["summary"].replace("**", "").split()) if found else ""

    @property
    def issues(self) -> int:
        """How many issues the summary says it found."""
        found = self.COUNT.search(self.body)
        if not found or found["n"].lower() == "no":
            return 0
        return int(found["n"])

    def violations(self) -> list[Violation]:
        """The ``<violation>`` entries, with their level and text."""
        found = []
        for match in self.VIOLATION.finditer(self.body):
            read = CubicLevel.read(match["body"])
            if read is not None:
                found.append(
                    Violation(match["path"], int(match["line"]), read[0], read[1])
                )
        return found
