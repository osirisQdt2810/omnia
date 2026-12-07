"""``core/reviewer/placement/placements``: a widget's own home first, then the corners (ADR-038)."""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.core.reviewer.placement.corner import CORNERS
from omnia.core.reviewer.placement.placements import Placements

_HOME = Placements("home", Text("At home", "Ở nhà"))


class TestPlacements:
    def test_the_home_comes_first_then_every_corner(self):
        assert _HOME.values == ("home", *CORNERS)
        assert list(_HOME.labels) == ["home", *CORNERS]
        assert _HOME.labels["home"].vi == "Ở nhà"

    def test_a_known_value_is_kept_and_anything_else_reads_as_home(self):
        # Synced: a value from a newer build, or a hand edit, is translated (ADR-024).
        for value in _HOME.values:
            assert _HOME.normalize(value) == value
        for value in ("centre", None, ["home"], ""):
            assert _HOME.normalize(value) == "home"
