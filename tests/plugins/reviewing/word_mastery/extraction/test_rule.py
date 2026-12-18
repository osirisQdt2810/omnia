"""How a field is read: Auto, Regex or Python, read leniently."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.extraction import (
    AUTO,
    PYTHON,
    REGEX,
    ExtractionRule,
)


class TestReading:
    def test_each_mode(self):
        assert ExtractionRule.of({"mode": REGEX, "pattern": "x"}).mode == REGEX
        assert (
            ExtractionRule.of({"mode": PYTHON, "code": "items-ab"}).code == "items-ab"
        )
        assert ExtractionRule.of({"mode": AUTO}) == ExtractionRule()

    def test_a_rule_missing_what_it_needs_is_auto(self):
        assert ExtractionRule.of({"mode": REGEX, "pattern": ""}) == ExtractionRule()
        assert ExtractionRule.of({"mode": PYTHON}) == ExtractionRule()
        assert ExtractionRule.of("regex") == ExtractionRule()

    def test_round_trip(self):
        for rule in (ExtractionRule(), ExtractionRule(REGEX, pattern=r"(\w+)")):
            assert ExtractionRule.of(rule.stored()) == rule
        assert not ExtractionRule().is_custom and ExtractionRule(REGEX, "x").is_custom
