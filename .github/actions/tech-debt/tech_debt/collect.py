"""A merged PR's open non-blocking findings as debt items (:class:`FindingCollector`).

Three places hold them:

- CodeRabbit's review **threads** still unresolved and labelled Minor, Trivial or Nitpick
  (:class:`~review_gate.coderabbit.thread.ReviewThread`);
- CodeRabbit's review **bodies**: the findings listed outside any thread (lines outside the
  diff, actionable entries, nitpicks; :class:`~review_gate.coderabbit.review_body.ReviewBody`)
  labelled Minor, Trivial or Nitpick, or carrying no severity at all: those are named by their
  section, ``Outside diff (no severity)`` or ``Actionable (no severity)``
  (:attr:`~review_gate.coderabbit.review_body.BodyFinding.label`); the gate never blocks them.
  A body entry with an inline thread of the same path and title on the PR, resolved or not, is
  that thread and is dropped: the thread is the source of truth, so a resolved one never comes
  back through a body. A body finding has no "resolved" state, so every review's body counts
  and the stable id folds repeats into one item;
- the **Claude review**: each shard's comments in order, read by :class:`ClaudeNotes`. A later
  comment re-checks the files it reviewed, so it replaces the earlier notes on those files; an
  earlier note on a file it did not review (a delta review covers only the files changed
  since) is kept. A comment with no ``Files reviewed`` list replaces them all.

Critical and Major findings never come here: the gate blocks the merge on them.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from typing import Any

from review_gate.coderabbit.review_body import ReviewBody
from review_gate.coderabbit.thread import ReviewThread
from tech_debt.claude_notes import ClaudeNotes
from tech_debt.item import DebtItem

Item = dict[str, Any]


class FindingCollector:
    """Collects the debt items of one merged PR."""

    #: CodeRabbit's labels that never block.
    NON_BLOCKING = ("Minor", "Trivial", "Nitpick")
    CODERABBIT = "coderabbitai[bot]"
    #: Who posts the Claude review comment (the action as ``claude[bot]``, or the workflow).
    CLAUDE = frozenset({"claude[bot]", "claude", "github-actions[bot]"})

    def __init__(self, pr: int) -> None:
        self._pr = pr

    def collect(
        self, threads: list[Item], reviews: list[Item], comments: list[Item]
    ) -> list[DebtItem]:
        """Return the PR's debt items, each id once, threads first."""
        items = (
            self.threads(threads)
            + self.bodies(reviews, threads)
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

    def bodies(
        self, reviews: list[Item], threads: list[Item] | None = None
    ) -> list[DebtItem]:
        """Return the non-blocking findings CodeRabbit listed in its review bodies, but those
        a CodeRabbit thread in ``threads`` (resolved or not) already holds."""
        held = {
            self.key(thread.path, thread.title)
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
                if self.key(finding.path, finding.title) in held:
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

    @staticmethod
    def key(path: str, title: str) -> tuple[str, str]:
        """The path and title a thread and a body entry share: markup (backticks, bold) and
        case dropped, so ``Use `x`.`` in a thread matches ``Use x.`` in a body."""
        text = re.sub(r"[`*]", "", title)
        return path, " ".join(text.split()).casefold().rstrip(".")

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
                if reviewed and i.path not in reviewed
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
