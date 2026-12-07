"""Tests for the review marker (:class:`ReviewMarker`).

A marker lets the next run skip a shard Claude already approved, so the property that matters
most is that nothing but the review job's own line counts as one: a person's comment, a marker
quoted mid-comment, or one under another shard's heading must all be ignored.
"""

from __future__ import annotations

import json

from scripts.ci.review_marker import ReviewMarker

SHA = "8e02f5df1c25fde6051dcda8cb47d8174474475c"


def _comment(
    shard: str = "gui",
    verdict: str = "APPROVE",
    *,
    login: str = "claude[bot]",
    created: str = "2026-12-07T15:00:00Z",
    sha: str = SHA,
    heading: str | None = None,
) -> dict:
    """Return a shard comment as the issues API lists it, the marker appended as CI does."""
    title = heading if heading is not None else f"## Claude review: {shard}"
    # Exactly what the workflow's printf appends.
    marker = f"<!-- omnia-review shard={shard} sha={sha} verdict={verdict} -->"
    body = f"{title}\n\nFindings.\n\nVERDICT: {verdict}\n\n{marker}"
    return {"user": {"login": login}, "created_at": created, "body": body}


class TestParsing:
    def test_a_bot_comment_with_its_marker_parses(self):
        marker = ReviewMarker.parse(_comment())
        assert marker == ReviewMarker("gui", SHA, "APPROVE")
        assert marker is not None and "Findings." in marker.body

    def test_render_round_trips(self):
        marker = ReviewMarker("core-runtime", SHA, "BLOCKING")
        comment = {
            "user": {"login": "github-actions[bot]"},
            "body": f"## Claude review: core-runtime\nx\n{marker.render()}\n",
        }
        assert ReviewMarker.parse(comment) == marker

    def test_a_persons_comment_never_counts(self):
        assert ReviewMarker.parse(_comment(login="osirisQdt2810")) is None
        assert ReviewMarker.parse(_comment(login="claude")) is None

    def test_a_marker_under_another_shards_heading_is_ignored(self):
        assert ReviewMarker.parse(_comment(heading="## Claude review: plugins")) is None

    def test_a_marker_that_is_not_the_last_line_is_ignored(self):
        comment = _comment()
        comment["body"] += "\nVERDICT: APPROVE"
        assert ReviewMarker.parse(comment) is None

    def test_a_comment_without_a_marker_is_ignored(self):
        body = "## Claude review: gui\n\nVERDICT: APPROVE"
        assert (
            ReviewMarker.parse({"user": {"login": "claude[bot]"}, "body": body}) is None
        )
        assert ReviewMarker.parse({"user": None, "body": None}) is None


class TestNewest:
    def test_the_newest_marker_per_shard_wins(self):
        comments = [
            _comment("gui", "APPROVE", created="2026-12-07T18:00:00Z", sha="b" * 40),
            _comment("gui", "BLOCKING", created="2026-12-07T15:00:00Z", sha="a" * 40),
            _comment("plugins", "BLOCKING", created="2026-12-07T16:00:00Z"),
        ]
        markers = ReviewMarker.newest(comments)
        assert markers == {
            "gui": ReviewMarker("gui", "b" * 40, "APPROVE"),
            "plugins": ReviewMarker("plugins", SHA, "BLOCKING"),
        }

    def test_only_bot_comments_count(self):
        comments = [
            _comment("gui", "BLOCKING", created="2026-12-07T15:00:00Z", sha="a" * 40),
            _comment("gui", "APPROVE", created="2026-12-07T18:00:00Z", login="someone"),
        ]
        assert ReviewMarker.newest(comments) == {
            "gui": ReviewMarker("gui", "a" * 40, "BLOCKING")
        }


class TestLoadComments:
    def test_paginated_pages_are_flattened(self):
        pages = (
            json.dumps([_comment("gui")])
            + "\n"
            + json.dumps([_comment("plugins")])
            + "\n"
        )
        assert [
            c["body"].splitlines()[0] for c in ReviewMarker.load_comments(pages)
        ] == [
            "## Claude review: gui",
            "## Claude review: plugins",
        ]

    def test_empty_output_is_no_comments(self):
        assert ReviewMarker.load_comments("") == []
        assert ReviewMarker.load_comments("[]\n") == []
