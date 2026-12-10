"""Tests for one GraphQL review thread (:class:`ReviewThread`)."""

from __future__ import annotations

from scripts.ci.review_gate.coderabbit.thread import ReviewThread
from tests.scripts.ci.review_gate.recorded import RecordedPullRequest


def threads(name: str) -> list[ReviewThread]:
    return [ReviewThread(node) for node in RecordedPullRequest(name).review_threads()]


class TestReviewThread:
    def test_an_open_labelled_thread_by_coderabbit_blocks(self):
        minor, resolved, trivial = threads("reviewed_unresolved_minor")
        assert minor.blocking().severity == "Minor"
        assert resolved.blocking() is None
        assert trivial.blocking() is None

    def test_a_thread_someone_else_opened_does_not(self):
        assert [t.blocking() for t in threads("nitpick_only")] == [None, None]

    def test_an_empty_thread_does_not(self):
        assert (
            ReviewThread({"isResolved": False, "comments": {"nodes": []}}).blocking()
            is None
        )
