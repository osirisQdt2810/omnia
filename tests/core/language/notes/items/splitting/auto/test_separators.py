"""Omnia's own item splitting: a list, else the first separator a field holds."""

from __future__ import annotations

import pytest

from omnia.core.language.notes.items.splitting import AutoSplitter

_SPLIT = AutoSplitter().split


class TestTheOrder:
    @pytest.mark.parametrize(
        ("field", "items"),
        [
            ("<ul><li>tough</li><li>hardy</li></ul>", ["tough", "hardy"]),
            ("tough; hardy, strong", ["tough", "hardy, strong"]),
            ("tough | hardy", ["tough", "hardy"]),
            ("tough · hardy", ["tough", "hardy"]),
            ("tough<br>hardy, strong", ["tough", "hardy, strong"]),
            ("tough, hardy, strong", ["tough", "hardy", "strong"]),
            ("tough", ["tough"]),
        ],
    )
    def test_the_first_that_applies(self, field, items):
        assert _SPLIT(field) == items

    def test_never_inside_parentheses(self):
        field = "rally (to recover, informally), bounce back"
        assert _SPLIT(field) == ["rally (to recover, informally)", "bounce back"]

    def test_markers_spaces_and_repeats_go(self):
        assert _SPLIT("• tough<br>- Tough<br>1. hardy<br><br>") == ["tough", "hardy"]

    def test_an_empty_field_has_no_items(self):
        assert _SPLIT("") == [] and _SPLIT("<br>") == []


class TestTheListedReading:
    @pytest.mark.parametrize(
        "field",
        [
            "pay off || in the long run",
            "<ul><li>pay off</li><li>in the long run</li></ul>",
            "<ol><li><b>pay off</b></li><li>in the long run</ol>",
            "pay off ||<br>in the long run ||",
        ],
    )
    def test_only_a_list_or_double_pipes_mark_items(self, field):
        assert AutoSplitter.listed(field) == ["pay off", "in the long run"]

    @pytest.mark.parametrize(
        "field",
        ["Yes, please", "colour; color", "tough<br>hardy", "a | b", "give up", ""],
    )
    def test_punctuation_inside_one_answer_marks_none(self, field):
        assert AutoSplitter.listed(field) == []
