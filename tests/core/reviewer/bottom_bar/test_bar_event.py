"""``core/reviewer/bottom_bar/bar_event``: the bar's messages, validated at the boundary."""

from __future__ import annotations

from omnia.core.reviewer.bottom_bar.bar_event import BarEvent


class TestParse:
    def test_a_hover_names_the_button_and_where_it_is(self):
        # Where: a fraction of the bar's width, so a zoomed card webview places it right.
        assert BarEvent.parse("hover", {"args": ["grading_status", "0.0840"]}) == (
            BarEvent("hover", "grading_status", 0.084)
        )

    def test_a_plugins_further_button_is_named_after_its_plugin(self):
        assert BarEvent.parse("hover", {"args": ["voice_answer.pron", "0.2"]}) == (
            BarEvent("hover", "voice_answer.pron", 0.2)
        )
        assert BarEvent.parse("hover", {"args": ["a.b.c", "0.2"]}) is None

    def test_a_place_is_clamped_to_the_bar_and_a_bad_one_is_its_start(self):
        assert BarEvent.parse("pin", {"args": ["p", "-0.2"]}).at == 0.0
        assert BarEvent.parse("pin", {"args": ["p", "1.7"]}).at == 1.0
        for bad in ("", "left", "nan", "inf", "-inf"):
            assert BarEvent.parse("pin", {"args": ["p", bad]}).at == 0.0

    def test_a_leave_needs_no_place_and_close_names_no_button(self):
        assert BarEvent.parse("leave", {"args": ["p"]}) == BarEvent("leave", "p", 0.0)
        assert BarEvent.parse("close", {"args": []}) == BarEvent("close")

    def test_anything_else_is_refused(self):
        refused = [
            ("open", {"args": ["p"]}),  # not an op of the bar
            ("hover", {"args": []}),  # no button
            ("hover", {"args": ["Bad Id", "0.1"]}),
            ("hover", {"args": "p"}),
            ("hover", {"args": ["p", 3]}),
            ("hover", {}),
        ]
        for op, data in refused:
            assert BarEvent.parse(op, data) is None, (op, data)
