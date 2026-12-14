"""One inline finding a model review source posted (:class:`LlmThread`), read back from GraphQL.

The gate posts with the workflow's token, so its comments are ``github-actions``'s, like every
other job's: a thread counts only when its first comment also carries the finding marker
:attr:`LlmThread.MARKER` (``<!-- omnia-llm-finding source=gemini severity=Major -->``), which
names the source and the severity. A comment by anyone else (CodeRabbit, Cubic, a person) is
never one. An open Critical/Major one blocks, outdated or not, until someone resolves it,
exactly like a CodeRabbit thread; Minor and Trivial ones go to the Tech debt issue.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from typing import Any

from review_gate.outcome import Finding

Item = dict[str, Any]


class LlmThread:
    """One GraphQL review thread, read as a model review finding (or not one)."""

    MARKER = "<!-- omnia-llm-finding source={source} severity={severity} -->"
    FOUND = re.compile(
        r"<!-- omnia-llm-finding source=(?P<source>[\w-]+) severity=(?P<severity>\w+) -->"
    )
    #: The workflow token's login: ``github-actions`` in GraphQL, ``github-actions[bot]`` in REST.
    AUTHORS = frozenset({"github-actions", "github-actions[bot]"})
    BLOCKING = ("Critical", "Major")
    TITLE = re.compile(r"^\*\*(?P<title>[^*].*?)\*\*$")

    def __init__(self, node: Item) -> None:
        self._node = node
        comments = (node.get("comments") or {}).get("nodes") or []
        self._first: Item = comments[0] if comments else {}
        author = (self._first.get("author") or {}).get("login") or ""
        found = self.FOUND.search(self._first.get("body") or "")
        self._found = found if author in self.AUTHORS else None

    @property
    def ours(self) -> bool:
        """Whether a model review source opened the thread, resolved or not."""
        return self._found is not None

    @property
    def open(self) -> bool:
        """Whether it is a model review finding still unresolved (outdated or not)."""
        return self.ours and not self._node.get("isResolved")

    @property
    def source(self) -> str:
        """The source that raised it (``gemini``, ``groq``, ``openrouter``)."""
        return self._found["source"] if self._found else ""

    @property
    def severity(self) -> str:
        """Critical, Major, Minor or Trivial; empty when not ours."""
        return self._found["severity"] if self._found else ""

    @property
    def title(self) -> str:
        """The finding's bold title line."""
        for line in (self._first.get("body") or "").splitlines():
            found = self.TITLE.match(line.strip())
            if found:
                return found["title"].strip()[:120]
        return "(untitled comment)"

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
        )
