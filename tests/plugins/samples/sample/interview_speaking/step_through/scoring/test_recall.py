"""A spoken part with no key phrase: the share of its words said (:class:`WordRecall`)."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.step_through.scoring import (
    WordRecall,
)


class TestWordRecall:
    def test_the_content_words_said(self):
        ratio = WordRecall.ratio(
            "Reads stay fast because the cache holds them.", "the cache keeps reads"
        )

        # reads, stay, fast, because, cache, holds, them: two of the seven were said.
        assert ratio == 2 / 7

    def test_a_part_of_short_words_only_is_zero(self):
        assert WordRecall.ratio("a b c", "a b c") == 0.0
