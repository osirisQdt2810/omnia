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

    def test_a_shorter_fence_does_not_close_a_longer_one(self):
        body = "````\n```\n## Context\n## Test Plan\n## Omnia checklist\n````\n"
        assert PullRequestBody(body).missing(REQUIRED) == REQUIRED

    def test_headings_inside_an_html_comment_do_not_count(self):
        body = "<!--\n## Context\n## Test Plan\n## Omnia checklist\n-->\n## Context\n"
        assert PullRequestBody(body).missing(REQUIRED) == [
            "## Test Plan",
            "## Omnia checklist",
        ]


class TestIndentation:
    """CommonMark: up to three spaces still make a heading or a fence; four make code."""

    def test_a_heading_indented_three_spaces_counts(self):
        assert "## Context" in PullRequestBody("   ## Context\n").headings()

    def test_four_spaces_is_code_not_a_heading(self):
        assert PullRequestBody("    ## Context\n").headings() == set()

    def test_an_indented_code_block_never_opens_a_fence(self):
        body = "    ```\n\n## Context\n"
        assert "## Context" in PullRequestBody(body).headings()
