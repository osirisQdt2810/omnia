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
    #: Files no reviewer has covered yet: a model entry hands them to the next model entry.
    left: tuple[str, ...] = ()
    #: ``Reviewed X of Y files (by gemini: a, groq: b)``, from the model entries.
    coverage: str = ""
    #: The model sources whose findings (any severity) are on the PR, in the order seen.
    sources: tuple[str, ...] = ()
    #: Per model source, how its findings fared (``openrouter: 2 unverifiable, …``).
    precision: str = ""

    @classmethod
    def fall_through(cls, reason: str) -> Outcome:
        """Return the answer of an entry that could not decide."""
        return cls(None, reason)

    def merge(self, later: Outcome) -> Outcome:
        """Combine this decision with a later entry's that reviewed what this one left:
        BLOCKING when either blocks, the findings of both, the later coverage."""
        blocking = BLOCKING in (self.verdict, later.verdict)
        return Outcome(
            BLOCKING if blocking else later.verdict,
            f"{self.reason}; then {later.reason}",
            tuple(dict.fromkeys((*self.findings, *later.findings))),
            tuple(dict.fromkeys((*self.notes, *later.notes))),
            later.summary or self.summary,
            later.left,
            later.coverage or self.coverage,
            tuple(dict.fromkeys((*self.sources, *later.sources))),
            later.precision or self.precision,
        )

    @property
    def decided(self) -> bool:
        """Whether this entry settled the gate (APPROVE, BLOCKING or DEFERRED)."""
        return self.verdict is not None
