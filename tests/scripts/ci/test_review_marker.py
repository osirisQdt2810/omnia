"""Tests for one shard's marker line (:class:`ReviewMarker`)."""

from __future__ import annotations

from scripts.ci.review_marker import ReviewMarker

SHA = "8e02f5df1c25fde6051dcda8cb47d8174474475c"


class TestTheLine:
    def test_render_shows_a_visible_note_and_hides_the_data(self):
        line = ReviewMarker("gui", SHA, "APPROVE", 42).render()
        assert line.startswith(
            "- Review marker: `gui` reviewed at `8e02f5d` → APPROVE <!-- "
        )
        assert line.endswith(f"shard=gui sha={SHA} verdict=APPROVE comment=42 -->")

    def test_render_round_trips(self):
        for marker in (
            ReviewMarker("core-runtime", SHA, "BLOCKING", 7),
            ReviewMarker("all", SHA, "APPROVE"),
        ):
            assert ReviewMarker.parse(marker.render()) == marker

    def test_a_line_without_a_marker_is_none(self):
        assert (
            ReviewMarker.parse("- Review marker: `gui` reviewed at `8e02f5d`") is None
        )
        assert ReviewMarker.parse("") is None

    def test_a_short_sha_is_not_a_marker(self):
        # The head commit is always recorded whole: a short one could name another commit.
        line = "<!-- omnia-review shard=gui sha=8e02f5d verdict=APPROVE -->"
        assert ReviewMarker.parse(line) is None
