"""One non-blocking finding as one line of the "Tech debt" checklist (:class:`DebtItem`).

Its id is stable: a hash of the source, the file and the title (never the line, which moves),
so the same finding seen again (a re-run, a later review repeating it) is the same item. A
finding that comes back on a newer PR after its item was closed is a *recurrence*
(:meth:`DebtItem.recurrence`): a new item whose id is derived from the old id and that PR.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class DebtItem:
    """One finding left open at merge."""

    title: str
    #: The file it is about; empty for a file-less (architecture) finding.
    path: str
    #: The line it is about; empty when unknown.
    line: str
    #: Minor, Trivial, Nitpick, Outside diff (no severity), Actionable (no severity)
    #: (CodeRabbit), Minor, Trivial (a model review source), or Nit, Note (Claude).
    severity: str
    #: ``coderabbit``, ``claude``, or a model review source (``gemini``, ``groq``,
    #: ``openrouter``).
    source: str
    #: The comment (thread, review or PR comment) that raised it.
    url: str
    #: The merged PR it was found on.
    pr: int
    #: The closed item this finding recurs, and how that one was closed (``fixed in #M``);
    #: both empty for a first sighting.
    recurs: str = ""
    closed_by: str = ""

    @property
    def id(self) -> str:
        """The stable id: 8 hex digits of sha256(source, path, title); for a recurrence, of
        the old id and the PR it came back on."""
        if self.recurs:
            key = f"{self.recurs}\n{self.pr}"
        else:
            title = " ".join(self.title.split()).casefold()
            key = f"{self.source}\n{self.path}\n{title}"
        return hashlib.sha256(key.encode("utf-8")).hexdigest()[:8]

    def recurrence(self, closed_by: str) -> DebtItem:
        """Return this finding as a recurrence of its own closed item (closed ``closed_by``)."""
        return replace(self, recurs=self.id, closed_by=closed_by)

    @property
    def where(self) -> str:
        """``path:line``, or the path alone when the line is unknown."""
        return f"{self.path}:{self.line}" if self.line else self.path

    def render(self) -> str:
        """Return the item as an open checklist line, ending in its id marker."""
        title = " ".join(self.title.replace("*", "").replace("<!--", "").split())
        # A file-less finding (an architecture one) names no file, so no path is read back.
        place = f"`{self.where}`" if self.where else "(no file)"
        recurs = (
            f" · recurrence of td:{self.recurs} ({self.closed_by})"
            if self.recurs
            else ""
        )
        return (
            f"- [ ] **{title}** — {place} · {self.severity} · {self.source}"
            f" · [comment]({self.url}) · from #{self.pr}{recurs} <!-- td:{self.id} -->"
        )
