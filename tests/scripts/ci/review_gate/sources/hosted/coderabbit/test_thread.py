"""Tests for one GraphQL review thread (:class:`ReviewThread`)."""

from __future__ import annotations

from review_gate.sources.hosted.coderabbit.thread import ReviewThread

from tests.scripts.ci.review_gate.recorded import RecordedPullRequest


def threads(name: str) -> list[ReviewThread]:
    return [ReviewThread(node) for node in RecordedPullRequest(name).review_threads()]


class TestReviewThread:
    def test_an_open_minor_thread_by_coderabbit_does_not_block(self):
        minor, resolved, trivial = threads("reviewed_unresolved_minor")
        assert minor.blocking() is None
        assert resolved.blocking() is None
        assert trivial.blocking() is None

    def test_a_thread_someone_else_opened_does_not(self):
        assert [t.blocking() for t in threads("nitpick_only")] == [None, None]

    def test_an_empty_thread_does_not(self):
        assert (
            ReviewThread({"isResolved": False, "comments": {"nodes": []}}).blocking()
            is None
        )

    def test_its_fields_are_readable_for_the_tech_debt_issue(self):
        minor, resolved, trivial = threads("reviewed_unresolved_minor")
        assert (minor.open, minor.severity, minor.title) == (
            True,
            "Minor",
            "Typo in the docstring.",
        )
        assert (minor.path, minor.line) == (
            "scripts/ci/review_gate/coderabbit/reading.py",
            "40",
        )
        assert minor.url.endswith("#discussion_r101")
        assert not resolved.open
        assert trivial.severity == "Trivial"
