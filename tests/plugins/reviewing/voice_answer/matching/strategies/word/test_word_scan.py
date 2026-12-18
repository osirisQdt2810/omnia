"""A one-word target, looked for try by try (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    SELF_CORRECTED,
    WORD,
    MatchLimits,
    MatchRequest,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.word.word_scan import (
    WordScan,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import FuzzyPhoneticScorer


def _scan(heard: str, target: str = "resilient", **limits: float):
    request = MatchRequest(
        (target,), WORD, tuple(heard.split()), settings=MatchLimits(**limits)
    )
    return WordScan(FuzzyPhoneticScorer(), "tolerant").match(request)


class TestWordScan:
    def test_the_first_try_is_fluent(self):
        result = _scan("resilient")

        assert (result.verdict, result.attempts, result.matched_span) == (
            FLUENT,
            1,
            (0, 1),
        )

    def test_x1_x2_x_x3_is_self_corrected(self):
        result = _scan("robust strong resilient tough")

        assert (result.verdict, result.attempts, result.matched_span) == (
            SELF_CORRECTED,
            3,
            (2, 3),
        )

    def test_framing_words_are_not_tries(self):
        result = _scan("i think the answer is resilient")

        assert (result.verdict, result.attempts) == (FLUENT, 1)

    def test_a_near_miss_is_the_word(self):
        assert _scan("recieve", target="receive").verdict == FLUENT

    def test_more_tries_than_allowed_is_a_guess(self):
        result = _scan("cat dog bird resilient")

        assert (result.verdict, result.reason) == (AMBIGUOUS, "too_many_attempts")

    def test_the_tries_allowed_are_a_setting(self):
        assert _scan("cat dog bird resilient", max_attempts=4).verdict == SELF_CORRECTED
        assert _scan("cat resilient", max_attempts=1).verdict == AMBIGUOUS

    def test_spraying_words_after_the_answer_is_a_guess(self):
        result = _scan("resilient cat dog bird fish")

        assert (result.verdict, result.reason) == (AMBIGUOUS, "too_long")

    @pytest.mark.parametrize(("cap", "verdict"), [(4.0, FLUENT), (3.5, AMBIGUOUS)])
    def test_the_extra_word_cap_is_a_setting(self, cap, verdict):
        assert _scan("resilient cat dog bird fish", extra_token_cap=cap).verdict == (
            verdict
        )

    def test_never_said_fails_with_the_tries_counted(self):
        result = _scan("robust strong")

        assert (result.verdict, result.attempts, result.matched_span) == (FAIL, 2, None)
