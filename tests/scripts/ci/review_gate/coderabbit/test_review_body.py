"""Tests for the findings a review lists only in its body (:class:`ReviewBody`)."""

from __future__ import annotations

from scripts.ci.review_gate.coderabbit.review_body import ReviewBody
from tests.scripts.ci.review_gate.recorded import RecordedPullRequest


def body_of(name: str) -> ReviewBody:
    review = RecordedPullRequest(name).reviews()[0]
    return ReviewBody(review["body"], review["html_url"])


class TestReviewBody:
    def test_a_body_only_item_in_a_major_section_is_a_finding(self):
        (finding,) = body_of("outside_diff_major").findings()
        assert (finding.severity, finding.title) == (
            "Major",
            "The retry loop never gives up.",
        )

    def test_inline_items_and_design_notes_are_skipped(self):
        assert body_of("full_review_minor").findings() == []

    def test_a_body_without_sections_has_none(self):
        assert ReviewBody("**Actionable comments posted: 0**", "u").findings() == []
