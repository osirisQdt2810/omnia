"""A card's answer matching: its own when it overrides, else the global settings."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.cards.match_setup import MatchSetup
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

GLOBAL = VoiceAnswerSettings(
    match_strategy="exact",
    max_attempts=4,
    match_coverage=0.8,
    self_correction_penalty=0.4,
    penalty_per_try=True,
    word_match=0.7,
)


class TestOf:
    def test_without_an_override_the_global_settings_decide(self):
        setup = MatchSetup.of(GLOBAL, {"match_strategy": "tolerant", "max_attempts": 1})

        assert (setup.strategy, setup.limits.max_attempts) == ("exact", 4)
        assert (setup.limits.min_coverage, setup.penalty, setup.per_try) == (
            0.8,
            0.4,
            True,
        )
        assert setup.limits.word_match == 0.7

    def test_an_override_takes_every_value_of_the_card(self):
        setup = MatchSetup.of(
            GLOBAL,
            {
                "match_override": True,
                "match_strategy": "tolerant",
                "max_attempts": 2,
                "match_coverage": 0.6,
                "self_correction_penalty": 0.1,
                "penalty_per_try": False,
                "word_match": 0.9,
            },
        )

        assert (setup.strategy, setup.limits.max_attempts) == ("tolerant", 2)
        assert (setup.limits.min_coverage, setup.penalty, setup.per_try) == (
            0.6,
            0.1,
            False,
        )
        assert setup.limits.word_match == 0.9

    @pytest.mark.parametrize(
        "key, stored",
        [
            ("match_strategy", "phonemes"),
            ("max_attempts", 0),
            ("match_coverage", 1.5),
            ("self_correction_penalty", 1.5),
            ("penalty_per_try", "yes"),
            ("word_match", 0.3),
        ],
    )
    def test_a_value_this_build_does_not_know_reads_as_the_global_one(
        self, key, stored
    ):
        own = MatchSetup.of(GLOBAL, {"match_override": True, key: stored})

        assert own == MatchSetup.of(GLOBAL, {})


class TestTheTooltipsGuideLink:
    def test_it_lands_on_a_heading_of_the_shipped_guide(self):
        from omnia.core.language.guides.catalog import GuideCatalog
        from omnia.plugins.reviewing.voice_answer.cards.match_fields import (
            TOLERANT_GUIDE,
        )
        from tests.conftest import REPO_ROOT

        path, _, anchor = TOLERANT_GUIDE.partition("#")
        catalog = GuideCatalog(REPO_ROOT / "docs" / "guidance")
        link = catalog.follow(catalog.document(path), f"README.md#{anchor}")

        assert link.document is not None and link.heading is not None
