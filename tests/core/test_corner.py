"""Tests for ``core/reviewer/corner``: the corners a reviewer widget may sit in."""

from __future__ import annotations

from omnia.core.i18n import Text
from omnia.core.reviewer.corner import (
    CORNER_LABELS,
    CORNERS,
    Placements,
    corner_css,
    normalize_corner,
)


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


class TestCornerCss:
    def test_places_the_selector_in_every_corner_by_its_modifier_class(self):
        css = corner_css("#w", "w--")
        assert "#w { position: fixed; display: flex; }" in css
        for corner in CORNERS:
            assert f"#w.w--{corner} {{" in css

    def test_the_top_corners_clear_the_flag_and_mark_star(self):
        css = corner_css("#w", "w--")
        assert "#w.w--top_right { top: 44px; right: 8px;" in css
        assert "#w.w--top_left { top: 44px; left: 8px;" in css

    def test_bottom_right_clears_auto_flips_ring_and_bottom_corners_stack_upwards(self):
        css = corner_css("#w", "w--")
        assert "#w.w--bottom_right { bottom: 8px; right: 72px;" in css
        assert css.count("flex-direction: column-reverse;") == 2


class TestPlacements:
    """A widget's own home first, then the corners (ADR-038)."""

    _HOME = Placements("home", Text("At home", "Ở nhà"))

    def test_the_home_comes_first_then_every_corner(self):
        assert self._HOME.values == ("home", *CORNERS)
        assert list(self._HOME.labels) == ["home", *CORNERS]
        assert self._HOME.labels["home"].vi == "Ở nhà"

    def test_a_known_value_is_kept_and_anything_else_reads_as_home(self):
        # Synced: a value from a newer build, or a hand edit, is translated (ADR-024).
        for value in self._HOME.values:
            assert self._HOME.normalize(value) == value
        for value in ("centre", None, ["home"], ""):
            assert self._HOME.normalize(value) == "home"
