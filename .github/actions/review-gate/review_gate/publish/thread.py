"""One inline finding a model review source posted (:class:`LlmThread`), read back from GraphQL.

The gate posts with the workflow's token, so its comments are ``github-actions``'s, like every
other job's: a thread counts only when its first comment also carries the finding marker
:attr:`LlmThread.MARKER` (``<!-- omnia-llm-finding source=gemini severity=Major -->``), which
names the source and the severity. A comment by anyone else (CodeRabbit, Cubic, a person) is
never one. The rest (blocking, audit) is :class:`SourceThread`'s.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re

from review_gate.findings.thread import Item, SourceThread

__all__ = ["Item", "LlmThread"]


class LlmThread(SourceThread):
    """One GraphQL review thread, read as a model review finding (or not one)."""

    MARKER = "<!-- omnia-llm-finding source={source} severity={severity} -->"
    FOUND = re.compile(
        r"<!-- omnia-llm-finding source=(?P<source>[\w-]+) severity=(?P<severity>\w+) -->"
    )
    #: The workflow token's login: ``github-actions`` in GraphQL, ``github-actions[bot]`` in REST.
    AUTHORS = frozenset({"github-actions", "github-actions[bot]"})
    TITLE = re.compile(r"^\*\*(?P<title>[^*].*?)\*\*$")

    def identify(self, author: str, body: str) -> tuple[str, str] | None:
        """The marker's source and severity, on a ``github-actions`` comment only."""
        found = self.FOUND.search(body)
        if author not in self.AUTHORS or not found:
            return None
        return found["source"], found["severity"]

    @property
    def title(self) -> str:
        """The finding's bold title line."""
        for line in self.body.splitlines():
            found = self.TITLE.match(line.strip())
            if found:
                return found["title"].strip()[:120]
        return "(untitled comment)"
