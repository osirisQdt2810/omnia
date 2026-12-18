"""The worked examples of ADR-112, end to end through one pipeline.

Stand-ins grade as the graders do by default (Answer Grading's typing: Good from 70 %, Easy off;
its choice: Hard from 50 %, Good from 80 %; Voice Answer: Hard from 50 %, Good from 80 %, Easy
from 95 %), each handing its own score to :meth:`EasePipeline.adjust` first. Memory Stages'
declarations are made as it makes them: a cue's hint on typed and spoken answers, a spoken answer
at a choice on spoken ones, a Level-2 round's reward on every answer. No plugin is imported, so
these pin the core's arithmetic whatever the plugins become.
"""

from __future__ import annotations

import types
from typing import Any, Optional

import pytest

from omnia.core.reviewer.ease_pipeline import (
    DifficultyReward,
    EasePipeline,
    GradeSource,
    HelpPenalty,
    MeasuredEase,
)

AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4
TYPED, CHOICE, SPOKEN = GradeSource.TYPED, GradeSource.CHOICE, GradeSource.SPOKEN
CARD = types.SimpleNamespace(id=1, reps=12)


def _banded(score: float, marks: tuple[tuple[float, int], ...]) -> int:
    """The grade of ``score`` by ``marks`` (``(from, grade)`` high to low), else Again."""
    return next((grade for cutoff, grade in marks if score >= cutoff), AGAIN)


class _Grader:
    """A grader stand-in: what it measured (None: nothing), adjusted, then its own bands."""

    def __init__(
        self, pipe: EasePipeline, marks: tuple[tuple[float, int], ...]
    ) -> None:
        self.pipe = pipe
        self.marks = marks
        self.measured: Optional[tuple[GradeSource, float]] = None

    def grade(self, card: Any, _ease: int, *, apply: bool = True) -> Any:
        if self.measured is None:
            return None
        source, score = self.measured
        adjusted = self.pipe.adjust(card, source, score)
        ease = _banded(adjusted.final, self.marks)
        return MeasuredEase(ease, adjusted.final, source, adjusted=adjusted)


class _Overdue:
    """Overdue Guard's shape: a measured grade from a trusted source stands."""

    def __init__(self) -> None:
        self.overdue = False

    def fold(self, _card: Any, ease: int, *, apply: bool = True) -> Optional[int]:
        if not self.overdue or ease <= HARD:
            return None
        trusted = isinstance(ease, MeasuredEase) and ease.source in (TYPED, SPOKEN)
        return None if trusted else HARD


_TYPED_MARKS = ((0.70, GOOD), (0.0, HARD))
_CHOICE_MARKS = ((0.80, GOOD), (0.50, HARD))
_VOICE_MARKS = ((0.95, EASY), (0.80, GOOD), (0.50, HARD))


def _pipeline(typed_marks=_TYPED_MARKS):
    pipe = EasePipeline()
    answers = _Grader(pipe, typed_marks)
    voice = _Grader(pipe, _VOICE_MARKS)
    guard = _Overdue()
    pipe.add_transformer("answers", answers.grade, 100, measures=frozenset({TYPED}))
    pipe.add_transformer("voice", voice.grade, 105, measures=frozenset({SPOKEN}))
    pipe.add_transformer("guard", guard.fold, 200, rule=True)
    return pipe, answers, voice, guard


def _hint(value: float) -> HelpPenalty:
    return HelpPenalty(value, {TYPED, SPOKEN}, "cue hint")


def _spoken_at_choice(value: float) -> HelpPenalty:
    return HelpPenalty(value, {SPOKEN}, "spoken at a choice")


LEVEL_TWO = DifficultyReward(0.5, {TYPED, CHOICE, SPOKEN}, "Memory Stages Level 2")


class TestExampleOneLevelTwoCueSpoken:
    """Level 2, a fill-blanks cue (5 %), said with a hesitation and typed into the box."""

    def _decide(self, spoken: float):
        pipe, answers, voice, _guard = _pipeline()
        pipe.declare("stages", CARD, _hint(0.05))
        pipe.declare("stages", CARD, LEVEL_TWO)
        answers.measured = (TYPED, 0.92)
        voice.measured = (SPOKEN, spoken)
        return pipe.decide(CARD, GOOD, ease_max=4)

    def test_each_grader_gets_its_own_adjusted_score(self):
        decision = self._decide(0.855)

        typed, spoken, *_ = decision.steps
        assert typed.score == pytest.approx(0.937)
        assert spoken.score == pytest.approx(0.906125)
        assert (typed.after, spoken.after) == (GOOD, GOOD)

    def test_voice_answer_measured_last_and_stands(self):
        decision = self._decide(0.855)

        assert decision.final == GOOD and decision.graded.plugin_id == "voice"
        assert decision.graded.adjustment_words() == (
            "penalty (cue hint −5%) · reward (Memory Stages Level 2 +50%)"
        )
        assert decision.graded.words() == "90.6% · Good"

    def test_a_wrong_answer_lands_on_the_reward_and_is_hard(self):
        decision = self._decide(0.0)

        assert decision.graded.score == 0.5 and decision.final == HARD


class TestExampleTwoLevelTwoChoiceClickedWrong:
    def test_the_spoken_penalty_is_skipped_and_the_reward_makes_it_hard(self):
        pipe = EasePipeline()
        choice = _Grader(pipe, _CHOICE_MARKS)
        pipe.add_transformer("answers", choice.grade, 100, measures=frozenset({CHOICE}))
        pipe.declare("stages", CARD, _spoken_at_choice(0.2))
        pipe.declare("stages", CARD, LEVEL_TWO)
        choice.measured = (CHOICE, 0.0)

        decision = pipe.decide(CARD, GOOD, ease_max=4)

        adjusted = decision.graded.adjusted
        assert (adjusted.penalty, adjusted.reward, adjusted.final) == (0.0, 0.5, 0.5)
        assert decision.final == HARD


class TestExampleThreeLevelOneCueTypedPerfectly:
    def test_the_hint_costs_three_percent_and_there_is_no_reward(self):
        pipe, answers, _voice, _guard = _pipeline()
        pipe.declare("stages", CARD, _hint(0.03))
        answers.measured = (TYPED, 1.0)

        decision = pipe.decide(CARD, AGAIN, ease_max=4)

        assert decision.graded.score == pytest.approx(0.97)
        assert decision.final == GOOD


class TestExampleFourLevelTwoTypedNinetyFive:
    def test_the_reward_never_makes_it_perfect(self):
        easy_at_100 = ((1.0, EASY), (0.70, GOOD), (0.0, HARD))
        pipe, answers, _voice, _guard = _pipeline(easy_at_100)
        pipe.declare("stages", CARD, LEVEL_TWO)
        answers.measured = (TYPED, 0.95)

        decision = pipe.decide(CARD, GOOD, ease_max=4)

        assert decision.graded.score == pytest.approx(0.975)
        assert decision.final == GOOD


class TestExampleEEverythingAtOnce:
    """Level 2, a fill-blanks cue, said slowly with hesitations, on an overdue card."""

    SPOKEN_SCORE = 1.0 * 0.875 * (1 - 0.10) * (1 - 0.0)

    def _decide(self, reward: bool):
        pipe, answers, voice, guard = _pipeline()
        guard.overdue = True
        pipe.declare("stages", CARD, _hint(0.05))
        if reward:
            pipe.declare("stages", CARD, LEVEL_TWO)
        answers.measured = (TYPED, 0.92)
        voice.measured = (SPOKEN, self.SPOKEN_SCORE)
        return pipe.decide(CARD, GOOD, ease_max=4)

    def test_the_trusted_spoken_good_stands_on_the_overdue_card(self):
        decision = self._decide(reward=True)

        typed, spoken = decision.steps
        assert typed.score == pytest.approx(0.937)
        assert spoken.score == pytest.approx(0.5 + 0.5 * 0.95 * self.SPOKEN_SCORE)
        assert decision.final == GOOD and decision.graded is spoken
        assert spoken.words() == "87.4% · Good"

    def test_without_the_reward_it_is_hard(self):
        decision = self._decide(reward=False)

        assert decision.graded.score == pytest.approx(0.95 * self.SPOKEN_SCORE)
        assert decision.final == HARD
