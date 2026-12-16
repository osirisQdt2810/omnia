"""A merged PR's open non-blocking findings as debt items (:class:`TechDebtExporter`).

Four places hold them:

- CodeRabbit's review **threads** still unresolved and labelled Minor, Trivial or Nitpick
  (:class:`~review_gate.sources.hosted.coderabbit.thread.ReviewThread`);
- CodeRabbit's review **bodies**: the findings listed outside any thread (lines outside the
  diff, actionable entries, nitpicks; :class:`~review_gate.sources.hosted.coderabbit.review_body.ReviewBody`)
  labelled Minor, Trivial or Nitpick, or carrying no severity at all: those are named by their
  section, ``Outside diff (no severity)`` or ``Actionable (no severity)``
  (:attr:`~review_gate.sources.hosted.coderabbit.review_body.BodyFinding.label`); the gate never blocks them.
  The "Minor comments: N" / "Nitpick comments: N" sections of a large review count with their
  severity, and so do its file-less architecture findings (no path: never touched or obsolete).
  A body entry with an inline thread of the same path and title on the PR, resolved or not, is
  that thread and is dropped: the thread is the source of truth, so a resolved one never comes
  back through a body. A body finding has no "resolved" state, so every review's body counts
  and the stable id folds repeats into one item;
- the **model review sources'** and **Cubic's** threads (``gemini``, ``groq``, ``openrouter``,
  ``cubic``; :class:`~review_gate.sources.threads.SourceThreads`), and a Critical/Major one a
  second provider did not confirm (as Minor); one an adjudicator ruled not a defect never is;
  the model sources' threads are
  :class:`~review_gate.publish.thread.LlmThread`) still unresolved and labelled Minor or Trivial,
  with that source as the item's source; only a ``github-actions`` comment carrying the
  gate's finding marker is one (never Cubic's, CodeRabbit's or a person's);
- the **Claude review** (comments by ``claude[bot]`` only): each shard's comments in order,
  read by :class:`ClaudeNotes`. A full review replaces the shard's earlier notes; a delta
  review (its ``Files reviewed`` section says so) re-checks only the files it lists, so an
  earlier note on another file is kept.

Critical and Major findings never come here: the gate blocks the merge on them.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from typing import Any

from review_gate.adjudication.verdict import Adjudication
from review_gate.sources.hosted.coderabbit.review_body import ReviewBody
from review_gate.sources.hosted.coderabbit.thread import ReviewThread
from review_gate.sources.threads import SourceThreads
from tech_debt.claude_notes import ClaudeNotes
from tech_debt.item import DebtItem

Item = dict[str, Any]


class TechDebtExporter:
    """Collects the debt items of one merged PR."""

    #: CodeRabbit's labels that never block.
    NON_BLOCKING = ("Minor", "Trivial", "Nitpick")
    CODERABBIT = "coderabbitai[bot]"
    #: Who posts the Claude review comment: the Claude app only. ``github-actions[bot]`` is
    #: shared by every job holding GITHUB_TOKEN, so its comments are never review notes.
    CLAUDE = frozenset({"claude[bot]"})
    #: Every source an item can come from (the model review sources by chain-entry name).
    SOURCES = ("coderabbit", "claude", "cubic", "gemini", "groq", "openrouter")

    def __init__(self, pr: int) -> None:
        self._pr = pr

    def collect(
        self, threads: list[Item], reviews: list[Item], comments: list[Item]
    ) -> list[DebtItem]:
        """Return the PR's debt items, each id once, threads first."""
        items = (
            self.threads(threads)
            + self.bodies(reviews, threads)
            + self.models(threads)
            + self.claude(comments)
        )
        unique: dict[str, DebtItem] = {}
        for item in items:
            unique.setdefault(item.id, item)
        return list(unique.values())

    def threads(self, nodes: list[Item]) -> list[DebtItem]:
        """Return the unresolved Minor/Trivial/Nitpick CodeRabbit threads."""
        found = []
        for node in nodes:
            thread = ReviewThread(node)
            if thread.open and thread.severity in self.NON_BLOCKING:
                found.append(
                    DebtItem(
                        thread.title,
                        thread.path,
                        thread.line,
                        thread.severity,
                        "coderabbit",
                        thread.url,
                        self._pr,
                    )
                )
        return found

    def models(self, nodes: list[Item]) -> list[DebtItem]:
        """Return the unresolved Minor/Trivial threads of the model sources and Cubic, and
        their Critical/Major ones a second provider did not confirm (as Minor)."""
        found = []
        for thread in SourceThreads.read(nodes):
            if not thread.open:
                continue
            severity = thread.severity
            if severity not in self.NON_BLOCKING:
                # The confirmation's own verdict: a later adjudication must not mask it.
                verdict = Adjudication.latest(thread.replies, confirmation=True)
                if not (verdict and verdict.clears):
                    continue
                severity = "Minor"
            found.append(
                DebtItem(
                    thread.title,
                    thread.path,
                    thread.line,
                    severity,
                    thread.source,
                    thread.url,
                    self._pr,
                )
            )
        return found

    def bodies(
        self, reviews: list[Item], threads: list[Item] | None = None
    ) -> list[DebtItem]:
        """Return the non-blocking findings CodeRabbit listed in its review bodies, but those
        a CodeRabbit thread in ``threads`` (resolved or not) already holds."""
        held = {
            ReviewBody.key(thread.path, thread.title)
            for thread in (ReviewThread(node) for node in threads or [])
            if thread.by_coderabbit
        }
        found = []
        for review in reviews:
            if (review.get("user") or {}).get("login") != self.CODERABBIT:
                continue
            for finding in ReviewBody(review.get("body") or "").findings():
                if finding.severity and finding.severity not in self.NON_BLOCKING:
                    continue
                if ReviewBody.key(finding.path, finding.title) in held:
                    continue
                found.append(
                    DebtItem(
                        finding.title,
                        finding.path,
                        finding.line,
                        finding.label,
                        "coderabbit",
                        review.get("html_url") or "",
                        self._pr,
                    )
                )
        return found

    def claude(self, comments: list[Item]) -> list[DebtItem]:
        """Return the non-blocking notes still standing in each shard's Claude reviews."""
        standing: dict[str, list[DebtItem]] = {}
        for comment in comments:
            if (comment.get("user") or {}).get("login") not in self.CLAUDE:
                continue
            body = comment.get("body") or ""
            shard = ClaudeNotes.shard(body)
            if shard is None:
                continue
            notes = ClaudeNotes(body)
            reviewed = notes.reviewed()
            kept = [
                i
                for i in standing.get(shard, [])
                if notes.delta() and i.path not in reviewed
            ]
            standing[shard] = kept + [
                DebtItem(
                    note.title,
                    note.path,
                    note.line,
                    note.severity,
                    "claude",
                    comment.get("html_url") or "",
                    self._pr,
                )
                for note in notes.notes()
            ]
        return [item for items in standing.values() for item in items]
