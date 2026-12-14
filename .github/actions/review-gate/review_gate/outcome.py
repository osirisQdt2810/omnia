"""What one reviewer of the review chain answered (:class:`Outcome`) and why (:class:`Finding`).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from dataclasses import dataclass

APPROVE = "APPROVE"
BLOCKING = "BLOCKING"
#: The chain reached ``claude``: the Claude review job decides, the gate does not.
DEFERRED = "DEFERRED"


@dataclass(frozen=True)
class Finding:
    """One open review finding marked Critical or Major."""

    severity: str
    title: str
    url: str
    #: ``path:line`` of the comment.
    where: str = ""
    #: The short SHA of the commit whose review raised it.
    commit: str = ""
    #: Who raised it, as the report names it ("CodeRabbit", "Gemini (gemini-3.5-flash)").
    reviewer: str = "CodeRabbit"

    def render(self) -> str:
        """Return the finding as one Markdown list item, saying which review raised it."""
        place = f" `{self.where}`" if self.where else ""
        origin = (
            f" — from {self.reviewer}'s review of `{self.commit}`, still unresolved"
            if self.commit
            else ""
        )
        return f"- **{self.severity}**{place}: [{self.title}]({self.url}){origin}"


@dataclass(frozen=True)
class Outcome:
    """One chain entry's answer: a verdict, or ``None`` to fall through to the next entry."""

    verdict: str | None
    reason: str
    #: The Critical/Major comments behind a BLOCKING verdict.
    findings: tuple[Finding, ...] = ()
    #: Findings shown with the verdict that never block (CodeRabbit's body-only entries
    #: with no severity).
    notes: tuple[Finding, ...] = ()
    #: What is still open, counted: ``0 Critical/Major open; non-blocking open: 3 Minor``.
    summary: str = ""

    @classmethod
    def fall_through(cls, reason: str) -> Outcome:
        """Return the answer of an entry that could not decide."""
        return cls(None, reason)

    @property
    def decided(self) -> bool:
        """Whether this entry settled the gate (APPROVE, BLOCKING or DEFERRED)."""
        return self.verdict is not None
