"""Tests for ``core/reviewer/corner``: the corners a reviewer widget may sit in."""

from __future__ import annotations

from omnia.core.reviewer.corner import CORNER_LABELS, CORNERS, normalize_corner


class TestNormalizeCorner:
    def test_every_corner_is_kept(self):
        for corner in CORNERS:
            assert normalize_corner(corner, "top_left") == corner

    def test_an_unknown_value_falls_back_to_the_callers_default(self):
        # A synced value from a newer build, or a hand edit, is translated, never refused.
        assert normalize_corner("centre", "top_left") == "top_left"
        assert normalize_corner(None, "bottom_right") == "bottom_right"
        assert normalize_corner(["top_right"], "top_left") == "top_left"


class TestCornerLabels:
    def test_every_corner_has_a_label_in_both_languages(self):
        assert set(CORNER_LABELS) == set(CORNERS)
        for label in CORNER_LABELS.values():
            assert str(label) and label.vi
