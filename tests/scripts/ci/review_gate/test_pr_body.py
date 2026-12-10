"""Tests for the PR description check (:class:`PullRequestBody`)."""

from __future__ import annotations

from review_gate.pr_body import PullRequestBody

REQUIRED = ["## Context", "## Test Plan", "## Omnia checklist"]


class TestPullRequestBody:
    def test_every_heading_present_passes(self):
        body = "## Context\r\nx\n## Test Plan  \n## Omnia checklist\n"
        assert PullRequestBody(body).missing(REQUIRED) == []

    def test_a_missing_heading_is_listed(self):
        assert PullRequestBody("## Context\n## Test Plan\n").missing(REQUIRED) == [
            "## Omnia checklist"
        ]

    def test_headings_inside_a_code_fence_do_not_count(self):
        body = "```\n## Context\n## Test Plan\n## Omnia checklist\n```\n"
        assert PullRequestBody(body).missing(REQUIRED) == REQUIRED
