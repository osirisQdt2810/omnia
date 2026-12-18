"""The strategy that tolerates nothing: today's behaviour (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    FAIL,
    FLUENT,
    PHRASE,
    WORD,
    ExactMatch,
    MatchRequest,
)


class TestExactMatch:
    def test_the_answer_alone_is_fluent(self):
        result = ExactMatch().match(
            MatchRequest(("pay", "off"), PHRASE, ("pay", "off"))
        )

        assert result.verdict == FLUENT

    @pytest.mark.parametrize(
        "heard",
        [
            ("cat", "resilient"),  # a wrong try first
            ("resiliant",),  # a near-miss
            ("resilient", "resilient", "dog"),
        ],
    )
    def test_anything_else_fails(self, heard):
        result = ExactMatch().match(MatchRequest(("resilient",), WORD, heard))

        assert result.verdict == FAIL
