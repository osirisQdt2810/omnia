"""``feedback/verdict/judge``: whether a spoken answer was right, as the spoken verdict says it:
the answer check's one judgement, the same the grade reads."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    VerdictJudge,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    CoverageReport,
    PhraseResult,
)
from omnia.plugins.reviewing.voice_answer.matching.grading import CoverageGrader
from omnia.plugins.reviewing.voice_answer.matching.judging import Judgement
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.score import SpokenAnswer

_JUDGE = VerdictJudge()
_SETTINGS = VoiceAnswerSettings(grade_from_coverage=True)


def _said(
    heard: str, answer: str = "pounce", key_phrases=(), *, stem: bool = True
) -> VoiceResult:
    """``heard`` checked as the question's take checks it."""
    checker = AnswerChecker(_SETTINGS, embedder=lambda: None, llm=lambda: None)
    model = ModelAnswer(answer, tuple(key_phrases), stem=stem)
    report = checker.first(heard, model, "en")
    return VoiceResult(1, heard, report=report, answer=model, language="en")


def _phrases(*covered: bool) -> VoiceResult:
    phrases = tuple(
        PhraseResult(f"p{i}", c, 1.0 if c else 0.0) for i, c in enumerate(covered)
    )
    return VoiceResult(1, "something said", report=CoverageReport(phrases=phrases))


class TestTheVerdict:
    def test_no_result_says_nothing(self):
        assert _JUDGE.judge(None) is None

    def test_a_take_that_heard_nothing_is_no_answer(self):
        assert _JUDGE.judge(_said("")) == NO_ANSWER

    def test_with_key_phrases_correct_only_when_every_one_is_reached(self):
        assert _JUDGE.judge(_phrases(True, True)) == CORRECT
        assert _JUDGE.judge(_phrases(True, False)) == INCORRECT

    def test_a_short_answer_said_exactly_is_correct_case_and_punctuation_aside(self):
        assert _JUDGE.judge(_said("Um, Pounce.")) == CORRECT

    def test_a_compound_split_or_joined_is_the_same_answer(self):
        # "nail brush" heard for "nailbrush" kept "Say it again" waiting for a "done".
        assert _JUDGE.judge(_said("Nail brush.", "nailbrush")) == CORRECT
        assert _JUDGE.judge(_said("icecream", "ice-cream")) == CORRECT
        assert _JUDGE.judge(_said("nail", "nailbrush")) == INCORRECT

    def test_the_same_letters_split_elsewhere_are_not_the_answer(self):
        assert _JUDGE.judge(_said("then ail", "the nail")) == INCORRECT
        assert _JUDGE.judge(_said("a nail brush", "a nailbrush")) == CORRECT

    def test_another_form_counts_only_while_words_are_stemmed(self):
        assert _JUDGE.judge(_said("pounced")) == CORRECT
        assert _JUDGE.judge(_said("pounced", stem=False)) == INCORRECT

    def test_another_word_is_incorrect(self):
        assert _JUDGE.judge(_said("pounds")) == INCORRECT

    def test_one_line_of_a_two_field_answer_counts(self):
        assert _JUDGE.judge(_said("to pounce", answer="pounce\nto pounce")) == CORRECT

    def test_a_long_answer_without_key_phrases_is_judged(self):
        long = (
            "we moved the meeting to friday because two of the team were travelling "
            "and needed more time"
        )
        assert _JUDGE.judge(_said(long, long)) == CORRECT
        assert _JUDGE.judge(_said("we moved the meeting", long)) == INCORRECT

    def test_a_guess_is_incorrect(self):
        result = _said("cat, dog, bird, fish, handstand", "handstand")
        assert _JUDGE.judge(result) == INCORRECT

    def test_a_language_without_word_breaks_gets_no_verdict(self):
        result = VoiceResult(1, "猫", report=CoverageReport(unsupported="ja"))
        assert _JUDGE.judge(result) is None


class TestTheVerdictAndTheGradeReadOneJudgement:
    @pytest.mark.parametrize(
        ("heard", "answer", "key_phrases"),
        [
            ("pounce", "pounce", ()),
            ("pounds", "pounce", ()),
            ("bounce back", "bounce back quickly", ("bounce back quickly",)),
            (
                "the meeting was moved to friday eleven in the morning",
                "the meeting was moved to friday at eleven in the morning",
                ("moved to friday", "at eleven", "in the morning"),
            ),
        ],
    )
    def test_they_agree(self, heard, answer, key_phrases):
        result = _said(heard, answer, key_phrases)
        judgement = Judgement.of(result.report)
        graded = (
            CoverageGrader.from_settings(_SETTINGS)
            .model()
            .score(result.report, SpokenAnswer(heard, "en"))
        )

        assert _JUDGE.judge(result) == judgement.verdict
        assert graded.correctness == pytest.approx(judgement.correctness)

    def test_the_answer_said_word_for_word_is_correct_whatever_the_key_phrases(self):
        result = _said(
            "uh the meeting was moved to friday at eleven in the morning",
            "the meeting was moved to friday at eleven in the morning",
            ("moved to friday", "at eleven", "in the morning", "with the client"),
        )
        judgement = Judgement.of(result.report)

        # The shortcut: Correct at 1.0, though a key phrase was never said.
        assert judgement.verdict == CORRECT and judgement.correctness == 1.0
