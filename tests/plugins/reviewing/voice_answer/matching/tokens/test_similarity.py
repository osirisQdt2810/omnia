"""How alike two spoken words are: spelling, word form and sound (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    ACCEPT,
    FuzzyPhoneticScorer,
    levenshtein_ratio,
)


class TestLevenshteinRatio:
    @pytest.mark.parametrize(
        ("a", "b", "ratio"),
        [
            ("cat", "cat", 1.0),
            ("cat", "cut", 2 / 3),
            ("", "", 1.0),
            ("abc", "", 0.0),
            ("kitten", "sitting", 1 - 3 / 7),
        ],
    )
    def test_ratio(self, a, b, ratio):
        assert levenshtein_ratio(a, b) == pytest.approx(ratio)


class TestFuzzyPhoneticScorer:
    def test_the_same_word_scores_one(self):
        assert FuzzyPhoneticScorer().score("resilient", "resilient") == 1.0

    @pytest.mark.parametrize(
        ("expected", "heard"),
        [
            ("environment", "enviroment"),  # a letter dropped
            ("accommodate", "acommodate"),
            ("receive", "recieve"),  # far by spelling, the same by sound
        ],
    )
    def test_asr_near_misses_are_accepted(self, expected, heard):
        assert FuzzyPhoneticScorer().score(expected, heard) >= ACCEPT

    @pytest.mark.parametrize(
        ("expected", "heard"),
        [
            ("make", "mike"),  # one consonant sound shared: too short to trust sound
            ("fill", "fell"),
            ("cat", "kit"),
            ("resilient", "robust"),
            ("night", "knot"),
        ],
    )
    def test_other_words_are_not(self, expected, heard):
        assert FuzzyPhoneticScorer().score(expected, heard) < ACCEPT

    def test_another_form_counts_when_forms_count(self):
        assert FuzzyPhoneticScorer().score("resilience", "resilient") >= ACCEPT

    def test_another_form_scores_nothing_when_only_the_word_counts(self):
        scorer = FuzzyPhoneticScorer(forms=False)

        assert scorer.score("resilience", "resilient") == 0.0

    def test_sound_is_english_only(self):
        assert FuzzyPhoneticScorer("vi").score("receive", "recieve") < ACCEPT
