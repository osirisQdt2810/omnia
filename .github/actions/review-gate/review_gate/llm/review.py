"""The PR review a model review source posts (:class:`LlmReview`), and finding it again.

ONE review per PR head (event ``COMMENT``): an inline comment per finding, so each is a thread
that can be resolved, and a short body naming the provider and model, what was reviewed, what
was skipped and why. The body carries :attr:`LlmReview.MARKER` with the head and the source:
a re-run on the same head finds it (:meth:`LlmReview.posted`) and reuses that result instead of
asking the model again. Each inline comment opens with its severity
(``_🟠 Major_ | gemini · `model```), then its bold title, its body and the finding marker
:attr:`~review_gate.llm.thread.LlmThread.MARKER`.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, ClassVar

from review_gate.llm.findings import LlmFinding
from review_gate.llm.thread import LlmThread

Item = dict[str, Any]


@dataclass(frozen=True)
class PostedReview:
    """A model review the gate posted earlier: the head it covered and its source."""

    head: str
    source: str
    url: str = ""


@dataclass(frozen=True)
class ReviewStats:
    """What one review covered, for its body and the gate's reason."""

    requests: int = 0
    reviewed: tuple[str, ...] = ()
    #: ``(path, why)`` for every changed file no request covered by rule.
    skipped: tuple[tuple[str, str], ...] = ()
    #: Files left out because the request cap or the time budget ran out.
    unreviewed: tuple[str, ...] = ()
    off_diff: int = 0
    invalid: int = 0
    repeated: int = 0
    #: The earlier head whose review this one continues (only files changed since).
    since: str = ""


class LlmReview:
    """One source's review of one head, rendered for the reviews API."""

    MARKER = "<!-- omnia-llm-review head={head} source={source} -->"
    FOUND = re.compile(
        r"<!-- omnia-llm-review head=(?P<head>[0-9a-f]+) source=(?P<source>[\w-]+) -->"
    )
    AUTHOR = "github-actions[bot]"
    BADGES: ClassVar[dict[str, str]] = {
        "Critical": "🔴",
        "Major": "🟠",
        "Minor": "🟡",
        "Trivial": "🔵",
    }
    LISTED = 10

    def __init__(self, source: str, label: str, model: str, head: str) -> None:
        self.source = source
        self.label = label
        self.model = model
        self.head = head

    @classmethod
    def posted(cls, reviews: Sequence[Item]) -> list[PostedReview]:
        """The model reviews the gate posted on the PR, oldest first."""
        found = []
        for review in reviews:
            if (review.get("user") or {}).get("login") != cls.AUTHOR:
                continue
            marker = cls.FOUND.search(review.get("body") or "")
            if marker:
                found.append(
                    PostedReview(
                        marker["head"], marker["source"], review.get("html_url") or ""
                    )
                )
        return found

    def comment(self, finding: LlmFinding) -> dict[str, Any]:
        """One inline comment of the review, on the finding's new-file line."""
        badge = self.BADGES.get(finding.severity, "")
        marker = LlmThread.MARKER.format(source=self.source, severity=finding.severity)
        title = finding.title.replace("*", "")
        body = (
            f"_{badge} {finding.severity}_ | {self.source} · `{self.model}`\n\n"
            f"**{title}**\n\n{finding.body}\n\n{marker}"
        )
        return {
            "path": finding.path,
            "line": finding.line,
            "side": "RIGHT",
            "body": body,
        }

    def body(self, findings: Sequence[LlmFinding], stats: ReviewStats) -> str:
        """The review's summary: provider, model, coverage and the count by severity."""
        counts = [
            f"{n} {severity}"
            for severity in self.BADGES
            if (n := sum(f.severity == severity for f in findings))
        ]
        found = ", ".join(counts) if counts else "no finding"
        scope = f" (files changed since `{stats.since[:7]}`)" if stats.since else ""
        lines = [
            f"## {self.label} review of `{self.head[:7]}`",
            "",
            f"**Provider:** {self.label} · **Model:** `{self.model}` ·"
            f" **Requests:** {stats.requests}",
            "",
            f"Reviewed {len(stats.reviewed)} file(s){scope}: {found}."
            " Critical and Major findings block the merge until their thread is resolved;"
            " Minor and Trivial ones go to the Tech debt issue after the merge.",
        ]
        dropped = []
        if stats.off_diff:
            dropped.append(f"{stats.off_diff} not on a diff line")
        if stats.invalid:
            dropped.append(f"{stats.invalid} incomplete")
        if stats.repeated:
            dropped.append(f"{stats.repeated} already reported")
        if dropped:
            lines += ["", f"Dropped: {', '.join(dropped)}."]
        if stats.unreviewed:
            lines += [
                "",
                f"**Not reviewed** (request cap or time budget reached):"
                f" {self._listed(stats.unreviewed)}.",
            ]
        if stats.skipped:
            skipped = [f"`{path}` ({why})" for path, why in stats.skipped]
            lines += ["", f"Skipped by rule: {', '.join(skipped[: self.LISTED])}"]
            if len(skipped) > self.LISTED:
                lines[-1] += f" and {len(skipped) - self.LISTED} more"
            lines[-1] += "."
        lines += ["", self.MARKER.format(head=self.head, source=self.source)]
        return "\n".join(lines)

    def payload(self, findings: Sequence[LlmFinding], stats: ReviewStats) -> Item:
        """The ``POST /pulls/{n}/reviews`` body."""
        return {
            "commit_id": self.head,
            "event": "COMMENT",
            "body": self.body(findings, stats),
            "comments": [self.comment(finding) for finding in findings],
        }

    def _listed(self, paths: Sequence[str]) -> str:
        shown = ", ".join(f"`{p}`" for p in paths[: self.LISTED])
        more = len(paths) - self.LISTED
        return f"{shown} and {more} more" if more > 0 else shown
