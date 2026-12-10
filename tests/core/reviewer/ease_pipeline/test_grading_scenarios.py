"""How the graders and the rule meet on one card (ADR-094), with stand-ins shaped like them.

No plugin is imported: each stand-in registers as its feature does (Answer Grading at 100
measuring typed answers and choices, Voice Answer at 105 measuring speech, Overdue Guard at 200
as a rule trusting by source), so these hold the core's fold whatever the plugins become.
"""

from __future__ import annotations

import types
from typing import Any, Optional

import pytest

from omnia.core.reviewer.ease_pipeline import EasePipeline, GradeSource, MeasuredEase

EASE_HARD, EASE_GOOD, EASE_EASY = 2, 3, 4
CARD = types.SimpleNamespace(id=1, reps=0)


class _Answers:
    """Answer Grading's shape: a staged choice wins over the box; the box reads the penalty."""

    def __init__(self, pipe: EasePipeline) -> None:
        self.pipe = pipe
        self.choice: Optional[float] = None
        self.typed: Optional[float] = None

    def grade(self, card: Any, _ease: int, *, apply: bool = True) -> Any:
        if self.choice is not None:
            # Choice ignores the help penalty: only its own slow deduction counts.
            ease = EASE_GOOD if self.choice >= 0.8 else EASE_HARD
            return MeasuredEase(ease, self.choice, GradeSource.CHOICE)
        if self.typed is None:
            return None
        score = self.typed * (1.0 - self.pipe.penalty(card))
        ease = EASE_EASY if score >= 0.95 else EASE_GOOD if score >= 0.7 else EASE_HARD
        return MeasuredEase(ease, score, GradeSource.TYPED)


class _Speech:
    """Voice Answer's shape: the take's coverage, its own bands, no help penalty."""

    def __init__(self) -> None:
        self.coverage: Optional[float] = None

    def grade(self, _card: Any, _ease: int, *, apply: bool = True) -> Any:
        if self.coverage is None:
            return None
        ease = EASE_GOOD if self.coverage >= 0.8 else EASE_HARD
        return MeasuredEase(ease, self.coverage, GradeSource.SPOKEN)


class _Guard:
    """Overdue Guard's shape: an overdue card's untrusted Good becomes Hard."""

    def __init__(self, trusted: frozenset[GradeSource]) -> None:
        self.trusted = trusted
        self.overdue = True

    def fold(self, _card: Any, ease: int, *, apply: bool = True) -> Optional[int]:
        if not self.overdue or ease <= EASE_HARD:
            return None
        if isinstance(ease, MeasuredEase) and ease.source in self.trusted:
            return None
        return EASE_HARD


def _setup(trusted: frozenset[GradeSource] = frozenset({GradeSource.TYPED})):
    pipe = EasePipeline()
    answers, speech, guard = _Answers(pipe), _Speech(), _Guard(trusted)
    pipe.add_transformer(
        "answers",
        answers.grade,
        100,
        measures=frozenset({GradeSource.TYPED, GradeSource.CHOICE}),
    )
    pipe.add_transformer(
        "speech", speech.grade, 105, measures=frozenset({GradeSource.SPOKEN})
    )
    pipe.add_transformer("guard", guard.fold, 200, rule=True)
    return pipe, answers, speech, guard


def _decide(pipe: EasePipeline, press: int = EASE_GOOD):
    return pipe.decide(CARD, press, ease_max=4)


class TestTwoGradersOnOneAnswer:
    """A spoken answer typed into the box: both measure it, the higher one decides."""

    def test_the_higher_priority_decides_and_the_other_swaps_in(self):
        pipe, answers, speech, guard = _setup()
        guard.overdue = False
        answers.typed, speech.coverage = 1.0, 0.6

        first = _decide(pipe)
        pipe.set_order_overrides({"speech": 90})
        swapped = _decide(pipe)

        assert (first.final, first.source) == (EASE_EASY, GradeSource.TYPED)
        assert (swapped.final, swapped.source) == (EASE_HARD, GradeSource.SPOKEN)
        assert [step.plugin_id for step in swapped.steps] == ["speech"]


class TestOverdueGuard:
    def test_an_untrusted_choice_good_becomes_hard(self):
        pipe, answers, _speech, _guard = _setup()
        answers.choice = 1.0

        decision = _decide(pipe)

        assert decision.final == EASE_HARD
        assert decision.decided_by.plugin_id == "guard"
        assert decision.source is GradeSource.CHOICE

    def test_a_trusted_typed_good_stands(self):
        pipe, answers, _speech, _guard = _setup()
        answers.typed = 0.8

        assert _decide(pipe).final == EASE_GOOD

    def test_a_press_is_lowered(self):
        pipe, *_ = _setup()

        decision = _decide(pipe, EASE_EASY)

        assert decision.final == EASE_HARD and decision.source is GradeSource.BUTTON

    def test_moved_before_the_graders_it_loses_its_cap(self):
        pipe, answers, _speech, _guard = _setup(trusted=frozenset())
        answers.typed = 0.8

        assert _decide(pipe).final == EASE_HARD  # the default order: capped
        pipe.set_order_overrides({"guard": 10})
        decision = _decide(pipe)

        assert decision.final == EASE_GOOD  # the measurement replaced the cap
        assert decision.decided_by.plugin_id == "answers"


class TestTheHelpPenalty:
    @pytest.mark.parametrize(("penalty", "ease"), [(0.0, EASE_EASY), (0.2, EASE_GOOD)])
    def test_a_spoken_answer_at_a_choice_loses_the_declared_penalty(
        self, penalty, ease
    ):
        pipe, answers, _speech, guard = _setup()
        guard.overdue = False
        pipe.declare_penalty("stages", CARD, penalty)
        answers.typed = 1.0  # said right, typed into the hidden box

        decision = _decide(pipe)

        assert decision.final == ease
        assert decision.penalty == penalty
        assert decision.graded.score == pytest.approx(1.0 - penalty)

    def test_a_click_ignores_the_declared_penalty(self):
        pipe, answers, _speech, guard = _setup()
        guard.overdue = False
        pipe.declare_penalty("stages", CARD, 0.5)
        answers.choice = 1.0

        decision = _decide(pipe)

        assert decision.final == EASE_GOOD and decision.graded.score == 1.0


@pytest.mark.parametrize(
    ("typed", "choice", "coverage"),
    [(1.0, None, None), (None, 1.0, None), (None, None, 0.9), (1.0, None, 0.9)],
)
class TestNoDoubleGrading:
    def test_exactly_one_step_measured(self, typed, choice, coverage):
        pipe, answers, speech, _guard = _setup()
        answers.typed, answers.choice, speech.coverage = typed, choice, coverage

        decision = _decide(pipe)

        assert sum(step.measured for step in decision.steps) == 1
