"""How alike two spoken words are: spelling, word form and sound (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.sounds import SoundRule
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    ACCEPT,
    FuzzyPhoneticScorer,
    SpanScorer,
)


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
            ("make", "mike"),  # one vowel apart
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


IPA = SoundRule("ipa")
EVEN = SoundRule("ipa", 0.5)
METAPHONE = SoundRule("metaphone")
_each_way = pytest.mark.parametrize("rule", [IPA, METAPHONE], ids=lambda r: r.algorithm)


def _score(expected: str, heard: str, rule: SoundRule, accept: float = ACCEPT) -> float:
    """The pair's score as the matchers get it: runs of words through the span scorer."""
    scorer = FuzzyPhoneticScorer("en", accept=accept, sound=rule)
    return SpanScorer(scorer).score(expected.split(), heard.split())


class TestTheReportedCase:
    """ "in so" was accepted for "ensue" at any Word match, 1.0 included."""

    @_each_way
    @pytest.mark.parametrize("accept", [0.8, 0.9, 1.0])
    def test_in_so_is_not_ensue(self, rule, accept):
        assert _score("ensue", "in so", rule, accept) < accept

    @_each_way
    def test_no_threshold_lifts_a_score(self, rule):
        scores = {_score("ensue", "in so", rule, at) for at in (0.8, 0.9, 1.0)}

        assert len(scores) == 1


class TestSpellingAndSound:
    @pytest.mark.parametrize(
        ("expected", "heard", "ipa", "even", "metaphone"),
        [
            ("ensue", "in so", 0.61, 0.575, 0.70),
            # Not in the dictionary: by Double Metaphone, half and half, in every column.
            ("ensue", "unsaw", 0.70, 0.70, 0.70),
            ("resilient", "resiliant", 0.90, 0.90, 0.90),
            ("lobsterpot", "loster pot", 0.879, 0.879, 0.879),
            ("adopt", "adapt", 0.80, 0.80, 0.90),
            ("allege", "elegy", 0.44, 0.45, 0.75),
            ("cereal", "serial", 0.867, 0.833, 0.833),
            ("fill", "fell", 0.70, 0.708, 0.875),
            ("lobsterpot", "lobster pot", 1.0, 1.0, 1.0),
        ],
    )
    def test_each_pair(self, expected, heard, ipa, even, metaphone):
        for rule, score in ((IPA, ipa), (EVEN, even), (METAPHONE, metaphone)):
            assert _score(expected, heard, rule) == pytest.approx(score, abs=0.001)

    def test_at_0_percent_only_the_spelling_counts(self):
        rule = SoundRule("ipa", 0.0)

        assert _score("cereal", "serial", rule) == pytest.approx(2 / 3, abs=1e-6)

    def test_at_60_percent_the_default_sound_weighs_a_little_more(self):
        assert SoundRule().ipa_share == 0.6
        assert _score("cereal", "serial", IPA) == pytest.approx(
            0.6 + 0.4 * 2 / 3, abs=1e-6
        )

    def test_at_100_percent_only_the_sound_counts(self):
        assert _score("cereal", "serial", SoundRule("ipa", 1.0)) == 1.0

    @pytest.mark.parametrize("share", [0.0, 0.6, 1.0])
    def test_the_weight_changes_nothing_under_double_metaphone(self, share):
        rule = SoundRule("metaphone", share)

        for expected, heard in (("adopt", "adapt"), ("cereal", "serial")):
            assert _score(expected, heard, rule) == _score(expected, heard, METAPHONE)

    @pytest.mark.parametrize("share", [0.0, 0.6, 1.0])
    def test_nor_for_a_word_the_dictionary_does_not_list(self, share):
        assert _score("ensue", "unsaw", SoundRule("ipa", share)) == pytest.approx(0.7)

    @_each_way
    def test_another_language_compares_spelling_only(self, rule):
        scorer = FuzzyPhoneticScorer("vi", sound=rule)

        assert scorer.score("cereal", "serial") == pytest.approx(2 / 3)

    @_each_way
    def test_numbers_have_no_sound(self, rule):
        assert _score("25", "26", rule) == 0.5


class TestTheWordMatchThreshold:
    """A scorer built for a stricter threshold keeps forms and homophones accepted."""

    @pytest.mark.parametrize(
        ("expected", "heard"),
        [
            ("resilient", "resilience"),
            ("their", "there"),
            ("theatre", "theater"),
            ("theater", "theatre"),
        ],
    )
    def test_a_form_a_homophone_and_another_spelling_are_raised_to_it(
        self, expected, heard
    ):
        assert FuzzyPhoneticScorer("en").score(expected, heard) == 0.9
        assert FuzzyPhoneticScorer("en", accept=0.95).score(expected, heard) == 0.95

    def test_another_language_has_no_second_spelling(self):
        assert FuzzyPhoneticScorer("fr").score("theatre", "theater") < 0.9

    def test_a_sound_alike_is_not(self):
        lenient, strict = (FuzzyPhoneticScorer("en", accept=at) for at in (0.8, 0.95))

        assert lenient.score("receive", "recieve") == strict.score("receive", "recieve")
