"""``feedback/verdict/judge``: whether a spoken answer was right, as the spoken verdict says it."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    VerdictJudge,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    CoverageReport,
    PhraseResult,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    FAIL,
    FLUENT,
    MatchResult,
)

_JUDGE = VerdictJudge()


def _short(heard: str, answer: str = "pounce", verdict: str = FLUENT) -> VoiceResult:
    report = CoverageReport(attempt=MatchResult(verdict, score=1.0))
    return VoiceResult(1, heard, report=report, answer=ModelAnswer(answer))


def _long(*covered: bool) -> VoiceResult:
    phrases = tuple(
        PhraseResult(f"p{i}", c, 1.0 if c else 0.0) for i, c in enumerate(covered)
    )
    return VoiceResult(1, "something said", report=CoverageReport(phrases=phrases))


class TestTheVerdict:
    def test_no_result_says_nothing(self):
        assert _JUDGE.judge(None) is None

    def test_a_take_that_heard_nothing_is_no_answer(self):
        assert _JUDGE.judge(_short("")) == NO_ANSWER

    def test_a_long_answer_is_correct_only_when_every_key_phrase_is_reached(self):
        assert _JUDGE.judge(_long(True, True)) == CORRECT
        assert _JUDGE.judge(_long(True, False)) == INCORRECT

    def test_a_short_answer_said_exactly_is_correct_case_and_punctuation_aside(self):
        assert _JUDGE.judge(_short("Pounce.")) == CORRECT

    def test_a_compound_split_or_joined_is_the_same_answer(self):
        # "nail brush" heard for "nailbrush" kept "Say it again" waiting for a "done".
        assert VerdictJudge().judge(_short("Nail brush.", "nailbrush")) == CORRECT
        assert VerdictJudge().judge(_short("icecream", "ice-cream")) == CORRECT
        assert VerdictJudge().judge(_short("nail", "nailbrush")) == INCORRECT

    def test_the_same_letters_split_elsewhere_are_not_the_answer(self):
        assert _JUDGE.judge(_short("then ail", "the nail")) == INCORRECT
        assert _JUDGE.judge(_short("a nail brush", "a nailbrush")) == CORRECT

    def test_another_form_of_the_word_is_not_correct(self):
        assert _JUDGE.judge(_short("pounced")) == INCORRECT

    def test_a_short_answer_the_strategy_refused_is_incorrect(self):
        assert _JUDGE.judge(_short("pounce", verdict=FAIL)) == INCORRECT

    def test_one_line_of_a_two_field_answer_counts(self):
        assert _JUDGE.judge(_short("to pounce", answer="pounce\nto pounce")) == CORRECT

    def test_a_long_answer_without_key_phrases_gets_no_verdict(self):
        result = VoiceResult(
            1, "a long answer", report=CoverageReport(answer_overlap=0.5)
        )
        assert _JUDGE.judge(result) is None

    def test_a_language_without_word_breaks_gets_no_verdict(self):
        result = VoiceResult(1, "猫", report=CoverageReport(unsupported="ja"))
        assert _JUDGE.judge(result) is None
