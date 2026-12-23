"""Each factor of the spoken score on its own (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.stt.provider import TimedWord
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import (
    HesitationFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.self_correction import (
    SelfCorrectionFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.speed import SpeedFactor
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    FLUENT,
    SELF_CORRECTED,
    MatchResult,
)


class TestSpeed:
    @pytest.mark.parametrize(
        ("latency", "factor"),
        [
            (None, 1.0),
            (1.2, 1.0),
            (2.0, 1.0),
            (3.0, 0.9375),
            (4.0, 0.875),
            (6.0, 0.75),
            (20.0, 0.75),
        ],
    )
    def test_grace_then_a_line_to_the_floor_at_the_wait(self, latency, factor):
        # Grace 2 s, floor 0.75 at the 6 s "Wait for you to speak".
        assert round(SpeedFactor().value(latency), 4) == factor

    def test_the_wait_is_the_learners_own(self):
        # Wait 10 s: 4 s is a quarter of the way from the grace (2 s) to it.
        assert SpeedFactor(wait_s=10.0).value(4.0) == 0.9375

    def test_each_extra_key_phrase_adds_grace(self):
        speed = SpeedFactor()

        assert speed.grace(3) == 3.0
        assert speed.value(3.0, phrases=3) == 1.0
        assert speed.value(4.5, phrases=3) == 0.875

    def test_no_extra_grace_is_one_fixed_grace(self):
        assert SpeedFactor(grace_per_extra_phrase_s=0.0).grace(4) == 2.0

    def test_a_wait_within_the_grace_is_a_step(self):
        assert SpeedFactor(4.0, 0.5, wait_s=3.0).value(4.5) == 0.5


class TestHesitation:
    @pytest.mark.parametrize(
        ("transcript", "count"),
        [
            ("evoke", 0),
            ("um evoke", 1),
            ("Um... evoke", 2),  # a filler and a long pause
            ("um… pull through, uh, get over… recover", 4),
            ("sooo evoke", 1),  # a stretched sound
            ("evoke...", 0),  # an ellipsis at the end is where it stopped
        ],
    )
    def test_it_counts_fillers_pauses_and_stretched_sounds(self, transcript, count):
        assert HesitationFactor().count(transcript) == count

    def test_word_timings_decide_the_pauses_when_given(self):
        words = (
            TimedWord("um", 0.0, 0.3),
            TimedWord("evoke", 1.0, 1.4),  # 0.7 s: not long
            TimedWord("evocation", 3.0, 3.5),  # 1.6 s: long
        )

        assert HesitationFactor().count("um… evoke… evocation", words) == 2

    def test_the_long_pause_is_a_setting(self):
        words = (TimedWord("evoke", 0.0, 0.4), TimedWord("evocation", 1.1, 1.5))

        assert HesitationFactor(long_pause_s=0.5).count("evoke evocation", words) == 1
        assert HesitationFactor().count("evoke evocation", words) == 0

    @pytest.mark.parametrize(
        ("hesitations", "phrases", "penalty"),
        [(1, 1, 0.0), (2, 1, 0.05), (3, 3, 0.0), (4, 3, 0.05), (9, 1, 0.15)],
    )
    def test_one_free_per_key_phrase_then_5_percent_capped_at_15(
        self, hesitations, phrases, penalty
    ):
        assert HesitationFactor().penalty(hesitations, phrases) == pytest.approx(
            penalty
        )


class TestSelfCorrection:
    def test_it_hits_the_corrected_phrase_share_only(self):
        attempt = MatchResult(SELF_CORRECTED, attempts=2)

        assert SelfCorrectionFactor().penalty(attempt, 1) == 0.25
        assert round(SelfCorrectionFactor().penalty(attempt, 3), 4) == 0.0833

    def test_per_phrase_it_never_passes_the_set_penalty(self):
        attempt = MatchResult(SELF_CORRECTED, attempts=3)

        assert SelfCorrectionFactor(per_try=True).penalty(attempt, 1) == 0.25
        # Two wrong tries on one of three phrases: 43.75% ÷ 3.
        assert (
            round(SelfCorrectionFactor(per_try=True).penalty(attempt, 3), 4) == 0.1458
        )

    def test_a_fluent_answer_pays_nothing(self):
        assert SelfCorrectionFactor().penalty(MatchResult(FLUENT), 1) == 0.0
        assert SelfCorrectionFactor().penalty(None, 1) == 0.0
