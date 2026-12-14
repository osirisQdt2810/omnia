"""A review thread read as one source's finding (:class:`SourceThread`), from GraphQL.

The shared part of every source whose findings live in inline threads: the model sources'
(:class:`~review_gate.publish.thread.LlmThread`) and Cubic's
(:class:`~review_gate.sources.hosted.cubic.thread.CubicThread`). An open Critical/Major one
blocks, outdated or not; a resolved one is audited
(:class:`~review_gate.adjudication.audit.ResolutionAudit`): resolving it alone does not clear
it. Minor and Trivial ones go to the Tech debt issue.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from review_gate.findings.finding import Finding

Item = dict[str, Any]


class SourceThread(ABC):
    """One GraphQL review thread, read as a finding of one source (or not one).

    A subclass says which first comments are its source's (:meth:`identify`: the source's
    id and the severity, or ``None``) and how to read the title; the rest is shared.
    """

    BLOCKING = ("Critical", "Major")

    def __init__(self, node: Item) -> None:
        self._node = node
        comments = (node.get("comments") or {}).get("nodes") or []
        self._comments: list[Item] = comments
        self._first: Item = comments[0] if comments else {}
        author = (self._first.get("author") or {}).get("login") or ""
        self._found = self.identify(author, self._first.get("body") or "")

    @abstractmethod
    def identify(self, author: str, body: str) -> tuple[str, str] | None:
        """``(source id, severity)`` when ``author``'s first comment ``body`` is one of this
        source's findings; ``None`` otherwise."""

    @property
    @abstractmethod
    def title(self) -> str:
        """The finding's title, as the report names it."""

    @property
    def ours(self) -> bool:
        """Whether this source opened the thread, resolved or not."""
        return self._found is not None

    @property
    def open(self) -> bool:
        """Whether it is this source's finding, still unresolved (outdated or not)."""
        return self.ours and not self._node.get("isResolved")

    @property
    def resolved(self) -> bool:
        """Whether someone resolved the thread."""
        return bool(self._node.get("isResolved"))

    @property
    def resolved_blocker(self) -> bool:
        """Whether it is a Critical/Major finding of this source someone resolved."""
        return (
            self.ours
            and bool(self._node.get("isResolved"))
            and self.severity in self.BLOCKING
        )

    @property
    def node_id(self) -> str:
        """The thread's GraphQL id (what a reply is posted to)."""
        return self._node.get("id") or ""

    @property
    def body(self) -> str:
        """The finding's comment, as posted."""
        return self._first.get("body") or ""

    @property
    def replies(self) -> list[tuple[str, str]]:
        """``(login, body)`` of every comment after the finding, in order."""
        return [(login, body) for login, _, body in self.answers]

    @property
    def reply_ids(self) -> list[int]:
        """The REST id (``databaseId``) of every comment after the finding; 0 when unknown."""
        return [int(c.get("databaseId") or 0) for c in self._comments[1:]]

    @property
    def answers(self) -> list[tuple[str, str, str]]:
        """``(login, author association, body)`` of every comment after the finding."""
        answers: list[tuple[str, str, str]] = []
        for comment in self._comments[1:]:
            login = (comment.get("author") or {}).get("login") or ""
            association = comment.get("authorAssociation") or ""
            answers.append((login, association, comment.get("body") or ""))
        return answers

    @property
    def commit_oid(self) -> str:
        """The (full when known) SHA of the commit whose review raised it."""
        commit = self._first.get("originalCommit") or {}
        return commit.get("oid") or commit.get("abbreviatedOid") or ""

    @property
    def original_lines(self) -> tuple[int, int]:
        """The first and last line it flagged in that commit's file; ``(0, 0)`` when
        unknown."""
        last = int(self._node.get("originalLine") or self._node.get("line") or 0)
        first = int(self._node.get("originalStartLine") or last)
        return min(first, last), last

    @property
    def outdated(self) -> bool:
        """Whether GitHub marked the thread outdated: the lines it flagged changed since."""
        return bool(self._node.get("isOutdated"))

    @property
    def head_line(self) -> int | None:
        """The line it sits on at the PR's head; ``None`` once outdated (GitHub could not
        map it), so nobody reads the original number against the head's file."""
        line = self._node.get("line")
        return int(line) if line else None

    @property
    def current_line(self) -> int:
        """The line it sits on at the PR's head (its original line once outdated)."""
        return int(self._node.get("line") or self.original_lines[1])

    @property
    def source(self) -> str:
        """The source that raised it (``gemini``, ``cubic`` …)."""
        return self._found[0] if self._found else ""

    @property
    def severity(self) -> str:
        """Critical, Major, Minor or Trivial; empty when not ours."""
        return self._found[1] if self._found else ""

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

    def known(self) -> str:
        """One line for a prompt's "already reported" list."""
        return f"{self.path}:{self.line} [{self.severity}] {self.title}"

    def blocking(self) -> Finding | None:
        """The thread as a gate finding when it is open and Critical or Major."""
        if not self.open or self.severity not in self.BLOCKING:
            return None
        return self.finding()

    def finding(self, status: str = "still unresolved") -> Finding:
        """The thread as a gate finding that blocks for ``status``."""
        where = f"{self.path}:{self.line}".rstrip(":")
        if self._node.get("isOutdated"):
            where += " (outdated)"
        commit = (self._first.get("originalCommit") or {}).get("abbreviatedOid") or ""
        return Finding(
            self.severity,
            self.title,
            self.url,
            where,
            commit,
            f"`{self.source}`",
            status,
        )
