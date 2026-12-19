"""A phrase or sentence target, aligned over what was said (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    PHRASE,
    SELF_CORRECTED,
    MatchLimits,
    MatchRequest,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.phrase.phrase_alignment import (
    PhraseAlignment,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import FuzzyPhoneticScorer

_SENTENCE = "the cat sat on the mat"
#: Ten words, so one missing word is exactly 0.9 coverage.
_TEN = "she always walks her small brown dog before every class"


def _align(heard: str, target: str = _SENTENCE, cues: tuple = (), **limits: float):
    request = MatchRequest(
        tuple(target.split()),
        PHRASE,
        tuple(heard.split()),
        settings=MatchLimits(**limits),
        cues=cues,
    )
    return PhraseAlignment(FuzzyPhoneticScorer(), "tolerant").match(request)


class TestPhraseAlignment:
    def test_the_sentence_said_is_fluent(self):
        result = _align(_SENTENCE)

        assert (result.verdict, result.coverage, result.matched_span) == (
            FLUENT,
            1.0,
            (0, 6),
        )

    def test_words_around_it_cost_nothing(self):
        assert _align(f"well {_SENTENCE} i think").verdict == FLUENT

    def test_a_false_start_and_a_restart_is_self_corrected(self):
        result = _align(f"the cat {_SENTENCE}")

        assert (result.verdict, result.attempts, result.matched_span) == (
            SELF_CORRECTED,
            2,
            (2, 8),
        )

    def test_a_word_put_in_is_a_variant_not_a_correction(self):
        assert _align("the cat sat down on the mat").verdict == FLUENT
        assert _align("the big cat sat", target="the cat sat").verdict == FLUENT

    def test_a_near_miss_put_in_before_its_word_is_a_wrong_try(self):
        assert _align("the cat sap sat on the mat").verdict == SELF_CORRECTED

    def test_a_repair_cue_after_a_try_is_self_corrected(self):
        # "trolley, sorry, shopping cart": the cue stood before "shopping".
        heard = "trolley shopping cart"
        assert _align(heard, "shopping cart", cues=(1,)).verdict == SELF_CORRECTED

    def test_a_cue_with_no_try_before_it_or_after_the_answer_is_not(self):
        assert _align(_SENTENCE, cues=(0,)).verdict == FLUENT
        assert _align(f"{_SENTENCE} {_SENTENCE}", cues=(6,)).verdict == FLUENT

    def test_a_lone_the_before_the_answer_is_no_restart(self):
        result = _align("the weather is the cat sat", target="the cat sat")

        assert (result.verdict, result.attempts) == (FLUENT, 1)

    def test_a_near_miss_word_still_aligns(self):
        result = _align("we receive it today", target="we recieve it today")

        assert result.verdict == FLUENT
        assert result.score < 1.0

    def test_order_is_kept(self):
        assert _align("mat the on sat cat the").verdict == FAIL

    def test_coverage_at_the_threshold_passes(self):
        result = _align(_TEN.replace(" small", ""), target=_TEN)

        assert (result.verdict, result.coverage) == (FLUENT, pytest.approx(0.9))

    def test_coverage_just_below_the_threshold_fails(self):
        heard = _TEN.replace(" small", "").replace(" brown", "")

        result = _align(heard, target=_TEN)

        assert (result.verdict, result.coverage) == (FAIL, pytest.approx(0.8))

    def test_the_coverage_is_a_setting(self):
        heard = _TEN.replace(" small", "").replace(" brown", "")

        assert _align(heard, target=_TEN, min_coverage=0.8).verdict == FLUENT

    def test_too_many_extra_words_is_a_guess(self):
        heard = f"{_SENTENCE} " + " ".join(f"w{n}" for n in range(19))

        result = _align(heard)

        assert (result.verdict, result.reason) == (AMBIGUOUS, "too_long")

    def test_too_many_restarts_is_a_guess(self):
        result = _align(f"the cat the cat {_SENTENCE}", max_attempts=2)

        assert (result.verdict, result.reason) == (AMBIGUOUS, "too_many_attempts")

    def test_nothing_alike_fails(self):
        assert _align("completely different words").verdict == FAIL


class TestTheGuidesWorkedExample:
    """The numbers the Voice Answer guide shows ("How Tolerant lines your words up")."""

    def test_cat_sat_heard_as_cat_sa_cat_sat(self):
        from omnia.plugins.reviewing.voice_answer.matching.tokens import ACCEPT

        scorer = FuzzyPhoneticScorer("en")
        target, heard = ("cat", "sat"), ("cat", "sa", "cat", "sat")

        assert round(scorer.score("sat", "sa"), 2) == 0.67  # under 0.80: no pair
        alignment = PhraseAlignment(scorer)._align(target, heard, ACCEPT)
        # sat <-> sat, cat <-> the second cat; the best cell is 2.
        assert [(p.target, p.heard) for p in alignment.pairs] == [(0, 2), (1, 3)]
        assert alignment.earned == 2
        result = PhraseAlignment(scorer).match(MatchRequest(target, PHRASE, heard))
        assert (result.verdict, result.coverage, result.attempts) == (
            SELF_CORRECTED,
            1.0,
            2,
        )
