"""``core/reviewer/bottom_bar/bar_event``: the bar's messages, validated at the boundary."""

from __future__ import annotations

from omnia.core.reviewer.bottom_bar.bar_event import BarEvent


class TestParse:
    def test_a_hover_names_the_button_and_its_left_edge(self):
        assert BarEvent.parse("hover", {"args": ["grading_status", "84"]}) == BarEvent(
            "hover", "grading_status", 84
        )

    def test_a_fractional_edge_is_rounded_down_and_a_bad_one_is_zero(self):
        assert BarEvent.parse("pin", {"args": ["p", "84.7"]}).x == 84
        for bad in ("", "left", "nan", "inf"):
            assert BarEvent.parse("pin", {"args": ["p", bad]}).x == 0

    def test_an_edge_is_clamped_to_the_screen(self):
        assert BarEvent.parse("hover", {"args": ["p", "-30"]}).x == 0
        assert BarEvent.parse("hover", {"args": ["p", "9" * 12]}).x == 100_000

    def test_a_leave_needs_no_edge_and_close_names_no_button(self):
        assert BarEvent.parse("leave", {"args": ["p"]}) == BarEvent("leave", "p", 0)
        assert BarEvent.parse("close", {"args": []}) == BarEvent("close")

    def test_anything_else_is_refused(self):
        refused = [
            ("open", {"args": ["p"]}),  # not an op of the bar
            ("hover", {"args": []}),  # no button
            ("hover", {"args": ["Bad Id", "1"]}),
            ("hover", {"args": "p"}),
            ("hover", {"args": ["p", 3]}),
            ("hover", {}),
        ]
        for op, data in refused:
            assert BarEvent.parse(op, data) is None, (op, data)
