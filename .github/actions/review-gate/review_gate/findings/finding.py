"""The two shapes of a finding: as a source raised it (:class:`RawFinding`) and as it blocks
the gate (:class:`Finding`).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class RawFinding:
    """One finding a source raised on a line, as parsed and before it is judged."""

    path: str
    line: int
    severity: str
    title: str
    body: str
    #: The exact code the finding criticises, as the model copied it (checked against the
    #: file by :class:`~review_gate.findings.verifier.FindingVerifier`).
    quote: str = ""
    #: How sure the source says it is (Cubic's 1-10); ``None`` when it does not say.
    confidence: int | None = None
    #: The comment it was read from (hosted bots post their own); empty for a model's.
    url: str = ""

    @property
    def key(self) -> tuple[str, str]:
        """``(path, title)``, case- and space-folded: the same finding raised twice."""
        return self.path, self.fold(self.title)

    @staticmethod
    def fold(title: str) -> str:
        """``title`` compared loosely: spaces, case, a final full stop and the escaping of
        ``<``/``>`` (:class:`~review_gate.findings.text.ModelText`) ignored, so a thread posted
        before or after the escaping matches the same finding."""
        plain = title.replace("&lt;", "<").replace("&gt;", ">")
        return " ".join(plain.split()).casefold().rstrip(".")


@dataclass(frozen=True)
class Finding:
    """One review finding marked Critical or Major that blocks: still open, or resolved
    without a fix and not cleared by an adjudicator (:attr:`status` says which)."""

    severity: str
    title: str
    url: str
    #: ``path:line`` of the comment.
    where: str = ""
    #: The short SHA of the commit whose review raised it.
    commit: str = ""
    #: Who raised it, as the report names it ("CodeRabbit", "Gemini (gemini-3.5-flash)").
    reviewer: str = "CodeRabbit"
    #: Why it still blocks, as the report says it after the review it came from.
    status: str = "still unresolved"

    def render(self) -> str:
        """Return the finding as one Markdown list item, saying which review raised it."""
        place = f" `{self.where}`" if self.where else ""
        origin = (
            f" — from {self.reviewer}'s review of `{self.commit}`, {self.status}"
            if self.commit
            else ""
        )
        # The title is model text: escaped, a `]` in it cannot close the label early.
        label = re.sub(r"([\\\[\]])", r"\\\1", self.title)
        return f"- **{self.severity}**{place}: [{label}]({self.url}){origin}"
