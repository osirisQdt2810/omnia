"""The strategies Voice Answer can be set to, by id (pure)."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    DEFAULT_STRATEGY,
    STRATEGIES,
    ExactMatch,
    MatchRequest,
    MatchResult,
    MatchStrategy,
    StrategyRegistry,
    TolerantMatch,
)


class _Echo(MatchStrategy):
    id = "echo"
    label = Text("Echo", "Echo")
    help = Text("Says what it was given", "Nói lại thứ nó nhận")

    def match(self, request: MatchRequest) -> MatchResult:
        return MatchResult("fail", strategy=self.id)


class TestTheShippedStrategies:
    def test_tolerant_is_the_default_and_exact_is_kept(self):
        assert DEFAULT_STRATEGY == "tolerant"
        assert STRATEGIES["tolerant"] is TolerantMatch
        assert STRATEGIES["exact"] is ExactMatch

    def test_an_unknown_id_builds_the_default(self):
        assert isinstance(STRATEGIES.create("from-a-newer-build"), TolerantMatch)

    def test_labels_and_help_cover_every_id(self):
        assert set(STRATEGIES.labels()) == set(STRATEGIES) == set(STRATEGIES.help())


class TestRegistering:
    def test_a_new_strategy_is_one_subclass_and_its_id(self):
        registry = StrategyRegistry()

        registry.register(_Echo)

        assert list(registry) == ["echo"]
        assert registry.labels() == {"echo": "Echo"}

    def test_registering_the_same_class_twice_is_harmless(self):
        registry = StrategyRegistry()
        registry.register(_Echo)

        registry.register(_Echo)

        assert len(registry) == 1

    def test_an_id_taken_by_another_class_is_refused(self):
        registry = StrategyRegistry()
        registry.register(_Echo)

        class Other(_Echo):
            pass

        with pytest.raises(ValueError, match="already registered"):
            registry.register(Other)

    def test_a_class_without_an_id_is_refused(self):
        class Nameless(_Echo):
            id = ""

        with pytest.raises(ValueError, match="no strategy id"):
            StrategyRegistry().register(Nameless)
