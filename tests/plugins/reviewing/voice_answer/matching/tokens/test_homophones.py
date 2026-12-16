"""Short English homophones score as one word; longer sound-alikes and near misses do not change."""

from __future__ import annotations

from itertools import combinations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    DisfluencyCleaner,
    FuzzyPhoneticScorer,
    Homophones,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.homophones import GROUPS
from omnia.plugins.reviewing.voice_answer.matching.tokens.similarity import SAME_WORD

_CLEANER = DisfluencyCleaner("en")


def _pairs():
    """Every pair of each group, as the cleaner writes a transcript without apostrophes."""
    for group in GROUPS:
        words = sorted({word.replace("'", "") for word in group})
        yield from combinations(words, 2)


class TestHomophones:
    @pytest.mark.parametrize(("a", "b"), list(_pairs()))
    def test_each_listed_pair_scores_as_one_word(self, a, b):
        assert FuzzyPhoneticScorer("en").score(a, b) == SAME_WORD

    @pytest.mark.parametrize(
        ("a", "b"),
        [("there", "their"), ("time", "thyme"), ("not", "knot"), ("site", "sight")],
    )
    def test_the_short_ones_metaphone_cannot_lift(self, a, b):
        assert FuzzyPhoneticScorer("en").score(a, b) == 0.9

    def test_a_contraction_without_its_apostrophe_is_listed(self):
        heard = _CLEANER.clean("theyre").tokens

        assert heard == ("theyre",)
        assert Homophones().alike("their", heard[0])

    def test_fill_and_fell_still_do_not_match(self):
        assert FuzzyPhoneticScorer("en").score("fill", "fell") < 0.8

    def test_accept_and_except_are_unchanged(self):
        assert FuzzyPhoneticScorer("en").score("accept", "except") == 0.85

    def test_a_word_is_not_its_own_homophone(self):
        assert not Homophones().alike("time", "time")

    def test_other_languages_have_none(self):
        assert FuzzyPhoneticScorer("vi").score("there", "their") < 0.8

    def test_there_are_60_to_80_groups(self):
        assert 60 <= len(GROUPS) <= 80
