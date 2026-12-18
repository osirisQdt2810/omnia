"""An item's answer part read with the learner's regular expression."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.extraction.answer_part import RegexPicker


class TestTheFirstMatch:
    def test_its_first_group_or_the_whole_match(self):
        assert RegexPicker(r"^(\w+ \w+)").pick("bounce back: recover") == "bounce back"
        assert RegexPicker(r"\w+").pick("(v) rally") == "v"

    def test_no_match_is_none(self):
        assert RegexPicker(r"\d+").pick("rally") is None
