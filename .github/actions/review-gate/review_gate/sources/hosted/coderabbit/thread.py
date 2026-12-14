"""One review thread CodeRabbit opened (:class:`ReviewThread`), from the GraphQL API.

A thread is a GraphQL ``PullRequestReviewThread``: ``isResolved``, ``isOutdated``, ``path``,
``line`` and its first comment (with the commit whose review raised it). CodeRabbit resolves a thread itself when a later commit fixes it
("✅ Addressed in commit …"); a person may resolve one they decline, with a reply saying why. An
open thread labelled Critical or Major (:class:`SeverityLabel`) blocks, outdated or not.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from typing import Any

from review_gate.findings.finding import Finding
from review_gate.sources.hosted.coderabbit.severity import SeverityLabel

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

    @property
    def open(self) -> bool:
        """Whether the thread is CodeRabbit's and still unresolved (outdated or not)."""
        return not self._node.get("isResolved") and self.by_coderabbit

    @property
    def by_coderabbit(self) -> bool:
        """Whether CodeRabbit opened the thread, resolved or not."""
        return ((self._first.get("author") or {}).get("login") or "") in self.BOTS

    @property
    def severity(self) -> str:
        """The finding's severity label (Critical … Nitpick); empty when it has none."""
        return SeverityLabel.label(self._first.get("body") or "")

    @property
    def title(self) -> str:
        """The finding's bold title line."""
        return self._title(self._first.get("body") or "")

    @property
    def path(self) -> str:
        """The file the thread is on."""
        return self._node.get("path") or ""

    @property
    def line(self) -> str:
        """The line it is on (its original line once outdated); empty when unknown."""
        return str(self._node.get("line") or self._node.get("originalLine") or "")

    @property
    def url(self) -> str:
        """The link to the thread's first comment."""
        return self._first.get("url") or ""

    def blocking(self) -> Finding | None:
        """Return the thread as a finding when it is open, CodeRabbit's, and labelled to block."""
        if not self.open or self.severity not in SeverityLabel.BLOCKING:
            return None
        where = f"{self.path}:{self.line}".rstrip(":")
        if self._node.get("isOutdated"):
            where += " (outdated)"
        commit = (self._first.get("originalCommit") or {}).get("abbreviatedOid") or ""
        return Finding(self.severity, self.title, self.url, where, commit)

    @classmethod
    def _title(cls, body: str) -> str:
        """Return the comment's title: its first line that is all bold, past the label line."""
        for line in body.splitlines():
            found = cls.TITLE.fullmatch(line.strip())
            if found and "<" not in found[1]:
                return found[1].strip()[:120]
        return "(untitled comment)"
