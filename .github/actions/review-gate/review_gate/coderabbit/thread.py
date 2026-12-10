"""One review thread CodeRabbit opened (:class:`ReviewThread`), from the GraphQL API.

A thread is a GraphQL ``PullRequestReviewThread``: ``isResolved``, ``isOutdated``, ``path``,
``line`` and its first comment (with the commit whose review raised it). CodeRabbit resolves a thread itself when a later commit fixes it
("✅ Addressed in commit …"); a person may resolve one they decline, with a reply saying why. An
open thread labelled Critical, Major or Minor (:class:`SeverityLabel`) blocks, outdated or not.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from typing import Any

from review_gate.coderabbit.severity import SeverityLabel
from review_gate.outcome import Finding

Item = dict[str, Any]


class ReviewThread:
    """One GraphQL review thread, judged as a blocking finding or not."""

    #: CodeRabbit's login: ``coderabbitai`` in GraphQL, ``coderabbitai[bot]`` in REST.
    BOTS = frozenset({"coderabbitai", "coderabbitai[bot]"})
    TITLE = re.compile(r"\*\*(.+?)\*\*")

    def __init__(self, node: Item) -> None:
        self._node = node
        comments = (node.get("comments") or {}).get("nodes") or []
        self._first: Item = comments[0] if comments else {}

    def blocking(self) -> Finding | None:
        """Return the thread as a finding when it is open, CodeRabbit's, and labelled to block."""
        if self._node.get("isResolved"):
            return None
        if ((self._first.get("author") or {}).get("login") or "") not in self.BOTS:
            return None
        body = self._first.get("body") or ""
        severity = SeverityLabel.blocking(body)
        if not severity:
            return None
        line = self._node.get("line") or self._node.get("originalLine") or ""
        where = f"{self._node.get('path') or ''}:{line}".rstrip(":")
        if self._node.get("isOutdated"):
            where += " (outdated)"
        commit = (self._first.get("originalCommit") or {}).get("abbreviatedOid") or ""
        return Finding(
            severity, self._title(body), self._first.get("url") or "", where, commit
        )

    @classmethod
    def _title(cls, body: str) -> str:
        """Return the comment's title: its first line that is all bold, past the label line."""
        for line in body.splitlines():
            found = cls.TITLE.fullmatch(line.strip())
            if found and "<" not in found[1]:
                return found[1].strip()[:120]
        return "(untitled comment)"
