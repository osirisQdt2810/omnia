"""Tests for what CodeRabbit still has open, counted (:class:`FindingTally`)."""

from __future__ import annotations

from review_gate.sources.hosted.coderabbit.review_body import BodyFinding
from review_gate.sources.hosted.coderabbit.tally import FindingTally
from review_gate.sources.hosted.coderabbit.thread import ReviewThread


def thread(severity: str, resolved: bool = False) -> ReviewThread:
    body = f"**<picture></picture> {severity}** · **Category**\n\n**A title.**"
    return ReviewThread(
        {
            "isResolved": resolved,
            "path": "a.py",
            "comments": {
                "nodes": [{"author": {"login": "coderabbitai"}, "body": body}]
            },
        }
    )


def finding(severity: str, section: str = "outside-diff") -> BodyFinding:
    return BodyFinding(severity, "A title.", "b.py", "3", section)


class TestTheCounts:
    def test_open_threads_and_body_findings_by_severity_and_place(self):
        tally = FindingTally.count(
            [thread("Major"), thread("Major", resolved=True), thread("Minor")],
            [finding("Major"), finding("Major"), finding("Trivial"), finding("")],
        )
        assert tally.blocking == 3
        assert tally.text() == (
            "3 Critical/Major open: 1 Major in a thread, 2 Major findings in the review"
            " body; non-blocking open: 1 Minor, 1 Trivial, 1 Outside diff (no severity)"
            " (logged to Tech debt)"
        )

    def test_nothing_open_says_so(self):
        tally = FindingTally.count([thread("Minor", resolved=True)], [])
        assert tally.text() == "0 Critical/Major open; no non-blocking finding open"

    def test_an_approve_with_non_blocking_findings_lists_them(self):
        tally = FindingTally.count(
            [thread("Minor"), thread("Minor"), thread("Minor")], [finding("Trivial")]
        )
        assert tally.text() == (
            "0 Critical/Major open; non-blocking open: 3 Minor, 1 Trivial (logged to"
            " Tech debt)"
        )
