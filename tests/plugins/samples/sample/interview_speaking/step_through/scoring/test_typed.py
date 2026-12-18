"""A typed part's share of characters right (:class:`TypedRatio`)."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.step_through.scoring import (
    TypedRatio,
)


class TestTypedRatio:
    def test_the_same_words_loosely_is_full(self):
        assert TypedRatio.ratio("Reads hit the DB.", "reads  hit the db") == 1.0

    def test_nothing_typed_is_zero(self):
        assert TypedRatio.ratio("Reads hit the DB.", "  ") == 0.0

    def test_half_typed_is_about_half(self):
        ratio = TypedRatio.ratio("abcdefgh", "abcd")

        assert ratio == 0.5

    def test_wrong_characters_cost_too(self):
        assert TypedRatio.ratio("abcd", "abcdxxxx") == 0.5
