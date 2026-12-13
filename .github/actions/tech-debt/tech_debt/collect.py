"""A merged PR's open non-blocking findings as debt items (:class:`FindingCollector`).

Three places hold them:

- CodeRabbit's review **threads** still unresolved and labelled Minor, Trivial or Nitpick
  (:class:`~review_gate.coderabbit.thread.ReviewThread`);
- CodeRabbit's review **bodies**: the findings listed outside any thread (lines outside the
  diff, nitpicks; :class:`~review_gate.coderabbit.review_body.ReviewBody`) labelled Minor,
  Trivial or Nitpick, or carrying no label at all (``Unlabelled``: the gate does not block
  them, so they are kept here rather than lost). A body finding has no "resolved" state, so
  every review's body counts and the stable id folds repeats into one item;
- the **Claude review**: the newest comment of each shard (a later review re-checks the
  earlier ones), read by :class:`ClaudeNotes`.

Critical and Major findings never come here: the gate blocks the merge on them.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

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
        items = self.threads(threads) + self.bodies(reviews) + self.claude(comments)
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

    def bodies(self, reviews: list[Item]) -> list[DebtItem]:
        """Return the non-blocking findings CodeRabbit listed in its review bodies."""
        found = []
        for review in reviews:
            if (review.get("user") or {}).get("login") != self.CODERABBIT:
                continue
            for finding in ReviewBody(review.get("body") or "").findings():
                if finding.severity and finding.severity not in self.NON_BLOCKING:
                    continue
                found.append(
                    DebtItem(
                        finding.title,
                        finding.path,
                        finding.line,
                        finding.severity or "Unlabelled",
                        "coderabbit",
                        review.get("html_url") or "",
                        self._pr,
                    )
                )
        return found

    def claude(self, comments: list[Item]) -> list[DebtItem]:
        """Return the non-blocking notes of each shard's newest Claude review comment."""
        newest: dict[str, Item] = {}
        for comment in comments:
            if (comment.get("user") or {}).get("login") not in self.CLAUDE:
                continue
            shard = ClaudeNotes.shard(comment.get("body") or "")
            if shard is not None:
                newest[shard] = comment
        found = []
        for comment in newest.values():
            for note in ClaudeNotes(comment.get("body") or "").notes():
                found.append(
                    DebtItem(
                        note.title,
                        note.path,
                        note.line,
                        note.severity,
                        "claude",
                        comment.get("html_url") or "",
                        self._pr,
                    )
                )
        return found
