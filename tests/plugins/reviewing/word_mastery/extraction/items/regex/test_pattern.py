"""Items read with the learner's regular expression."""

from __future__ import annotations

import re

import pytest

from omnia.plugins.reviewing.word_mastery.extraction.items import RegexSplitter


class TestMatches:
    def test_every_match_or_its_first_group(self):
        assert RegexSplitter(r"\b[a-z]+\b").split("tough, Hardy & strong") == [
            "tough",
            "strong",
        ]
        assert RegexSplitter(r"\[(\w+)\]").split("[tough] x [hardy]") == [
            "tough",
            "hardy",
        ]

    def test_the_text_has_no_markup(self):
        assert RegexSplitter(r"\w+").split("<b>tough</b>") == ["tough"]

    def test_a_bad_pattern_is_refused(self):
        with pytest.raises(re.error):
            RegexSplitter("(")
