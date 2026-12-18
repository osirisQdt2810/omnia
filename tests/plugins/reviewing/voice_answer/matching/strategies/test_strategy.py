"""The contract every registered matching strategy keeps, on the same fixtures (pure).

A new strategy registered with ``@register_strategy`` is picked up here without an edit: each
test runs once per id in ``STRATEGIES``.
"""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    FAIL,
    FLUENT,
    PHRASE,
    STRATEGIES,
    VERDICTS,
    WORD,
    MatchRequest,
    MatchResult,
    MatchStrategy,
)

_IDS = list(STRATEGIES)

#: Shared inputs: a word and a phrase, said exactly, said wrong, and not said at all.
_SAID_EXACTLY = [
    MatchRequest(("resilient",), WORD, ("resilient",)),
    MatchRequest(("pay", "off"), PHRASE, ("pay", "off")),
]
_NOT_SAID = [
    MatchRequest(("resilient",), WORD, ("banana",)),
    MatchRequest(("pay", "off"), PHRASE, ("grow", "up")),
    MatchRequest(("resilient",), WORD, ()),
]
_ANY = [
    *_SAID_EXACTLY,
    *_NOT_SAID,
    MatchRequest(("resilient",), WORD, ("cat", "dog", "resilient")),
    MatchRequest(("the", "cat", "sat"), PHRASE, ("the", "cat", "the", "cat", "sat")),
    MatchRequest(("happy",), WORD, ("sad", "happy"), competitors=(("sad",),)),
]


@pytest.fixture(params=_IDS)
def strategy(request) -> MatchStrategy:
    return STRATEGIES.create(request.param)


class TestEveryStrategy:
    def test_it_declares_an_id_a_label_and_help_in_both_languages(self, strategy):
        assert strategy.id in STRATEGIES
        assert strategy.label and strategy.label.vi
        assert strategy.help and strategy.help.vi

    @pytest.mark.parametrize("request_", _ANY)
    def test_its_result_is_well_formed(self, strategy, request_):
        result = strategy.match(request_)

        assert isinstance(result, MatchResult)
        assert result.verdict in VERDICTS
        assert 0.0 <= result.score <= 1.0
        assert 0.0 <= result.coverage <= 1.0
        assert result.attempts >= 0
        assert result.strategy == strategy.id
        assert (result.matched_span is None) == (result.verdict == FAIL)
        assert result.payload()["verdict"] == result.verdict

    @pytest.mark.parametrize("request_", _SAID_EXACTLY)
    def test_an_answer_said_exactly_is_fluent(self, strategy, request_):
        result = strategy.match(request_)

        assert (result.verdict, result.coverage) == (FLUENT, 1.0)
        assert result.matched_span == (0, len(request_.transcript_tokens))

    @pytest.mark.parametrize("request_", _NOT_SAID)
    def test_an_answer_not_said_fails(self, strategy, request_):
        assert strategy.match(request_).verdict == FAIL

    @pytest.mark.parametrize("request_", _ANY)
    def test_it_is_deterministic(self, strategy, request_):
        assert strategy.match(request_) == strategy.match(request_)
