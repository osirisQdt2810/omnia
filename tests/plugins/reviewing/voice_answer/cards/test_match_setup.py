"""A card's answer matching: its own when it overrides, else the global settings."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.cards.match_setup import MatchSetup
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.grading import EASE_GOOD, EASE_HARD

GLOBAL = VoiceAnswerSettings(
    match_strategy="exact",
    max_attempts=4,
    match_coverage=0.8,
    self_corrected_grade="good",
    repair_step=2,
)


class TestOf:
    def test_without_an_override_the_global_settings_decide(self):
        setup = MatchSetup.of(GLOBAL, {"match_strategy": "tolerant", "max_attempts": 1})

        assert (setup.strategy, setup.limits.max_attempts) == ("exact", 4)
        assert (setup.limits.min_coverage, setup.self_corrected, setup.repair_step) == (
            0.8,
            EASE_GOOD,
            2,
        )

    def test_an_override_takes_every_value_of_the_card(self):
        setup = MatchSetup.of(
            GLOBAL,
            {
                "match_override": True,
                "match_strategy": "tolerant",
                "max_attempts": 2,
                "match_coverage": 0.6,
                "self_corrected_grade": "hard",
                "repair_step": 0,
            },
        )

        assert (setup.strategy, setup.limits.max_attempts) == ("tolerant", 2)
        assert (setup.limits.min_coverage, setup.self_corrected, setup.repair_step) == (
            0.6,
            EASE_HARD,
            0,
        )

    @pytest.mark.parametrize(
        "key, stored",
        [
            ("match_strategy", "phonemes"),
            ("max_attempts", 0),
            ("match_coverage", 1.5),
            ("self_corrected_grade", "easy"),
            ("repair_step", 9),
        ],
    )
    def test_a_value_this_build_does_not_know_reads_as_the_global_one(
        self, key, stored
    ):
        own = MatchSetup.of(GLOBAL, {"match_override": True, key: stored})

        assert own == MatchSetup.of(GLOBAL, {})
