"""Omnia's own answer part: an item's words before its details."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.extraction.answer_part import AutoPicker

_PICK = AutoPicker().pick


class TestTheAnswerPart:
    @pytest.mark.parametrize(
        ("item", "answer"),
        [
            ("bounce back (informal): to recover quickly", "bounce back"),
            ("(v) recover", "recover"),
            ("adj. hardy", "hardy"),
            ("noun: resilience", "resilience"),
            ("• rally: to recover", "rally"),
            ("<b>tough</b> (of people)", "tough"),
            ("give up", "give up"),
        ],
    )
    def test_labels_markers_and_details_go(self, item, answer):
        assert _PICK(item) == answer

    def test_nothing_left_is_none(self):
        assert _PICK("(v)") is None and _PICK("") is None
