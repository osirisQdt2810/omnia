"""The PR review a model review source posts (:class:`Publisher`), and finding it again.

ONE review per PR head and source (event ``COMMENT``): an inline comment per finding, so each is
a thread that can be resolved, and a short body naming the provider and model, the files it
reviewed, those it left to the next reviewer and why, and those skipped by rule. The body
carries :attr:`Publisher.MARKER` with the head and the source, and :attr:`Publisher.FILES` with
the files it covered: a re-run on the same head finds it (:meth:`Publisher.posted`) and reuses
that result instead of asking the model again. Each inline comment opens with its severity
(``_🟠 Major_ | gemini · `model```), then its bold title, its body and the finding marker
:attr:`~review_gate.publish.thread.LlmThread.MARKER`.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, ClassVar

from review_gate.findings.finding import RawFinding
from review_gate.publish.thread import LlmThread

Item = dict[str, Any]


@dataclass(frozen=True)
class PostedReview:
    """A model review the gate posted earlier: the head it covered and its source."""

    head: str
    source: str
    url: str = ""
    #: The files it covered; ``None`` when the body does not list them (the whole PR).
    files: tuple[str, ...] | None = None
    #: Findings it dropped as unverifiable, and Critical/Major ones it posted as Minor
    #: because a second provider did not confirm them.
    unverifiable: int = 0
    unconfirmed: int = 0


@dataclass(frozen=True)
class ReviewStats:
    """What one review covered, for its body and the gate's reason."""

    requests: int = 0
    reviewed: tuple[str, ...] = ()
    #: ``(path, why)`` for every changed file no request covered by rule.
    skipped: tuple[tuple[str, str], ...] = ()
    #: Files left for the next reviewer, because the review stopped part-way.
    unreviewed: tuple[str, ...] = ()
    #: Why it stopped part-way ("request cap (8) reached", a quota error …).
    stopped: str = ""
    off_diff: int = 0
    invalid: int = 0
    repeated: int = 0
    #: The earlier head whose review this one continues (only files changed since).
    since: str = ""
    #: Findings dropped because their quote or claim did not hold up against the code.
    unverifiable: int = 0
    #: Critical/Major findings a second provider did not confirm (posted as Minor).
    unconfirmed: int = 0


class Publisher:
    """One source's review of one head, rendered for the reviews API."""

    MARKER = "<!-- omnia-llm-review head={head} source={source} -->"
    FOUND = re.compile(
        r"<!-- omnia-llm-review head=(?P<head>[0-9a-f]+) source=(?P<source>[\w-]+) -->"
    )
    FILES = "<!-- omnia-llm-files {files} -->"
    FILES_FOUND = re.compile(r"<!-- omnia-llm-files (?P<files>\[.*?\]) -->", re.DOTALL)
    PRECISION = "<!-- omnia-llm-precision unverifiable={unverifiable} unconfirmed={unconfirmed} -->"
    PRECISION_FOUND = re.compile(
        r"<!-- omnia-llm-precision unverifiable=(?P<unverifiable>\d+)"
        r" unconfirmed=(?P<unconfirmed>\d+) -->"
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
            body = review.get("body") or ""
            marker = cls.FOUND.search(body)
            if marker:
                precision = cls.PRECISION_FOUND.search(body)
                found.append(
                    PostedReview(
                        marker["head"],
                        marker["source"],
                        review.get("html_url") or "",
                        cls._files(body),
                        int(precision["unverifiable"]) if precision else 0,
                        int(precision["unconfirmed"]) if precision else 0,
                    )
                )
        return found

    @classmethod
    def _files(cls, body: str) -> tuple[str, ...] | None:
        found = cls.FILES_FOUND.search(body)
        if not found:
            return None
        try:
            files = json.loads(found["files"])
        except ValueError:
            return None
        return tuple(str(f) for f in files) if isinstance(files, list) else None

    def comment(self, finding: RawFinding) -> dict[str, Any]:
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

    def body(self, findings: Sequence[RawFinding], stats: ReviewStats) -> str:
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
        if stats.unverifiable:
            dropped.append(
                f"{stats.unverifiable} unverifiable (the quoted code or the claim did not"
                " hold up against the file)"
            )
        if dropped:
            lines += ["", f"Dropped: {', '.join(dropped)}."]
        if stats.unconfirmed:
            lines += [
                "",
                f"Posted as Minor: {stats.unconfirmed} Critical/Major finding(s) a second"
                " provider did not confirm.",
            ]
        if stats.reviewed:
            lines += [
                "",
                f"<details><summary>Files reviewed ({len(stats.reviewed)})</summary>",
                "",
                *(f"- `{path}`" for path in stats.reviewed),
                "",
                "</details>",
            ]
        if stats.unreviewed:
            why = stats.stopped or "stopped part-way"
            lines += [
                "",
                f"**Left to the next reviewer** ({why}): {len(stats.unreviewed)} file(s),"
                f" {self._listed(stats.unreviewed)}.",
            ]
        if stats.skipped:
            skipped = [f"`{path}` ({why})" for path, why in stats.skipped]
            lines += ["", f"Skipped by rule: {', '.join(skipped[: self.LISTED])}"]
            if len(skipped) > self.LISTED:
                lines[-1] += f" and {len(skipped) - self.LISTED} more"
            lines[-1] += "."
        lines += [
            "",
            self.PRECISION.format(
                unverifiable=stats.unverifiable, unconfirmed=stats.unconfirmed
            ),
            self.MARKER.format(head=self.head, source=self.source),
            self.FILES.format(files=json.dumps(list(stats.reviewed))),
        ]
        return "\n".join(lines)

    def payload(self, findings: Sequence[RawFinding], stats: ReviewStats) -> Item:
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
