"""Omnia's own item splitting: a list, else the first separator a field holds."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.extraction.items import AutoSplitter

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
