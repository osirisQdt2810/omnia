"""One inline finding Cubic posted (:class:`CubicThread`), read back from GraphQL.

A thread counts when its first comment is Cubic's (``cubic-dev-ai``) and carries a P-level
line; its severity is :meth:`CubicLevel.severity` of that level and Cubic's confidence. The
rest (blocking while open, the audit once resolved) is :class:`SourceThread`'s.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re

from review_gate.findings.thread import SourceThread
from review_gate.sources.hosted.cubic.levels import CubicLevel


class CubicThread(SourceThread):
    """One GraphQL review thread, read as a Cubic finding (or not one)."""

    AUTHORS = frozenset({"cubic-dev-ai", "cubic-dev-ai[bot]"})
    SOURCE = "cubic"
    #: The diff excerpt Cubic attaches to an inline comment; its last line is the line the
    #: comment is on.
    CONTEXT = re.compile(r"<file context>\n(?P<lines>.*?)\n</file context>", re.DOTALL)

    def identify(self, author: str, body: str) -> tuple[str, str] | None:
        """``("cubic", severity)`` for a Cubic comment with a P-level line."""
        read = CubicLevel.read(body)
        if author not in self.AUTHORS or read is None:
            return None
        return self.SOURCE, CubicLevel.severity(read[0], CubicLevel.confidence(body))

    @property
    def level(self) -> str:
        """Cubic's own level (``P1``); empty when not Cubic's."""
        read = CubicLevel.read(self.body) if self.ours else None
        return read[0] if read else ""

    @property
    def text(self) -> str:
        """The finding's text after its level."""
        read = CubicLevel.read(self.body) if self.ours else None
        return read[1] if read else ""

    @property
    def quote(self) -> str:
        """The code the comment is on (the last line of its file context, without the diff
        sign); empty when Cubic attached none."""
        found = self.CONTEXT.search(self.body) if self.ours else None
        if not found:
            return ""
        lines = [
            line for line in found["lines"].splitlines() if not line.startswith("@@")
        ]
        last = lines[-1] if lines else ""
        return last[1:] if last[:1] in ("+", " ", "-") else last

    @property
    def confidence(self) -> int | None:
        """Cubic's confidence in it (1-10), when it says."""
        return CubicLevel.confidence(self.body)

    @property
    def title(self) -> str:
        """The first sentence of the finding."""
        return CubicLevel.title(self.text) or "(untitled comment)"
