"""The default strategy: hesitation-tolerant, with an anti-guessing check (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    AMBIGUOUS,
    FLUENT,
    PHRASE,
    SELF_CORRECTED,
    WORD,
    MatchRequest,
    TolerantMatch,
)


def _match(target: str, heard: str, *competitors: str):
    words = tuple(target.split())
    request = MatchRequest(
        words,
        WORD if len(words) == 1 else PHRASE,
        tuple(heard.split()),
        competitors=tuple(tuple(c.split()) for c in competitors),
    )
    return TolerantMatch().match(request)


class TestTolerantMatch:
    def test_a_word_goes_to_the_word_scan(self):
        assert _match("resilient", "robust resilient").verdict == SELF_CORRECTED

    def test_a_phrase_goes_to_the_alignment(self):
        assert _match("pay off", "pay pay off").verdict == SELF_CORRECTED

    def test_it_names_itself_on_the_result(self):
        assert _match("resilient", "resilient").strategy == "tolerant"


class TestAntiGuessing:
    def test_the_synonym_and_the_antonym_said_is_a_guess(self):
        result = _match("happy", "sad happy", "sad")

        assert (result.verdict, result.reason) == (AMBIGUOUS, "competitor")

    def test_several_listed_choices_said_is_a_guess(self):
        result = _match("in the long run", "over time in the long run", "over time")

        assert result.verdict == AMBIGUOUS

    def test_the_answer_alone_is_still_fluent(self):
        assert _match("happy", "happy", "sad", "angry").verdict == FLUENT

    def test_a_competitor_equal_to_the_target_is_ignored(self):
        assert _match("happy", "happy", "happy").verdict == FLUENT
