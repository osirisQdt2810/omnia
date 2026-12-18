"""How the graders and the rule meet on one card (ADR-094, ADR-104), with stand-ins like them.

No plugin is imported: each stand-in registers as its feature does (Answer Grading at 100
measuring typed answers and choices, Voice Answer at 105 measuring speech, Overdue Guard at 200
as a rule trusting by source), so these hold the core's fold whatever the plugins become.
"""

from __future__ import annotations

import types
from typing import Any, Optional

import pytest

from omnia.core.reviewer.ease_pipeline import (
    EasePipeline,
    GradeSource,
    HelpPenalty,
    MeasuredEase,
)

EASE_HARD, EASE_GOOD, EASE_EASY = 2, 3, 4
CARD = types.SimpleNamespace(id=1, reps=0)


class _Answers:
    """Answer Grading's shape: a staged choice wins over the box; each score is adjusted."""

    def __init__(self, pipe: EasePipeline) -> None:
        self.pipe = pipe
        self.choice: Optional[float] = None
        self.typed: Optional[float] = None

    def grade(self, card: Any, _ease: int, *, apply: bool = True) -> Any:
        if self.choice is not None:
            score = self.pipe.adjust(card, GradeSource.CHOICE, self.choice).final
            ease = EASE_GOOD if score >= 0.8 else EASE_HARD
            return MeasuredEase(ease, score, GradeSource.CHOICE)
        if self.typed is None:
            return None
        score = self.pipe.adjust(card, GradeSource.TYPED, self.typed).final
        ease = EASE_EASY if score >= 0.95 else EASE_GOOD if score >= 0.7 else EASE_HARD
        return MeasuredEase(ease, score, GradeSource.TYPED)


class _Speech:
    """Voice Answer's shape: the take's coverage, adjusted, by its own bands."""

    def __init__(self, pipe: EasePipeline) -> None:
        self.pipe = pipe
        self.coverage: Optional[float] = None

    def grade(self, card: Any, _ease: int, *, apply: bool = True) -> Any:
        if self.coverage is None:
            return None
        score = self.pipe.adjust(card, GradeSource.SPOKEN, self.coverage).final
        ease = EASE_GOOD if score >= 0.8 else EASE_HARD
        return MeasuredEase(ease, score, GradeSource.SPOKEN)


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
    answers, speech, guard = _Answers(pipe), _Speech(pipe), _Guard(trusted)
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
    """A spoken answer typed into the box: both measure it, the lower one decides (ADR-104)."""

    def test_by_default_voice_answer_replaces_answer_grading(self):
        pipe, answers, speech, guard = _setup()
        guard.overdue = False
        answers.typed, speech.coverage = 1.0, 0.6

        decision = _decide(pipe)

        assert (decision.final, decision.source) == (EASE_HARD, GradeSource.SPOKEN)
        typed, spoken = decision.steps
        assert decision.replaced_by(typed) is spoken

    def test_moved_below_voice_answer_answer_grading_decides(self):
        pipe, answers, speech, guard = _setup()
        guard.overdue = False
        answers.typed, speech.coverage = 1.0, 0.6
        pipe.set_order_overrides({"answers": 110})

        decision = _decide(pipe)

        assert (decision.final, decision.source) == (EASE_EASY, GradeSource.TYPED)
        assert [step.plugin_id for step in decision.steps] == ["speech", "answers"]

    def test_a_lower_grader_that_heard_nothing_leaves_the_typed_grade(self):
        pipe, answers, _speech, guard = _setup()
        guard.overdue = False
        answers.typed = 1.0

        decision = _decide(pipe)

        assert (decision.final, decision.source) == (EASE_EASY, GradeSource.TYPED)

    def test_overdue_guard_folds_after_over_the_grade_that_stood(self):
        # Spoken is not trusted here: the guard lowers the spoken Good that replaced the typed.
        pipe, answers, speech, _guard = _setup(trusted=frozenset({GradeSource.TYPED}))
        answers.typed, speech.coverage = 1.0, 0.9

        decision = _decide(pipe)

        assert decision.final == EASE_HARD
        assert decision.decided_by.plugin_id == "guard"
        assert decision.source is GradeSource.SPOKEN

    def test_a_note_types_own_order_puts_answer_grading_last(self, monkeypatch):
        from omnia.core.system import anki_compat

        pipe, answers, speech, guard = _setup()
        guard.overdue = False
        answers.typed, speech.coverage = 1.0, 0.6
        pipe.set_order_overrides({}, {"77": {"answers": 110}})
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda card: card.ntid)

        own = pipe.decide(types.SimpleNamespace(id=2, ntid=77), EASE_GOOD, ease_max=4)
        other = pipe.decide(types.SimpleNamespace(id=3, ntid=5), EASE_GOOD, ease_max=4)

        assert own.source is GradeSource.TYPED and own.final == EASE_EASY
        assert other.source is GradeSource.SPOKEN and other.final == EASE_HARD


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
    @pytest.mark.parametrize(("penalty", "ease"), [(0.0, EASE_GOOD), (0.2, EASE_HARD)])
    def test_a_spoken_answer_at_a_choice_loses_the_declared_penalty(
        self, penalty, ease
    ):
        pipe, _answers, speech, guard = _setup()
        guard.overdue = False
        spoken_only = HelpPenalty(penalty, {GradeSource.SPOKEN}, "spoken")
        pipe.declare("stages", CARD, spoken_only)
        speech.coverage = 0.95

        decision = _decide(pipe)

        assert decision.final == ease
        assert decision.graded.score == pytest.approx(0.95 * (1.0 - penalty))

    def test_a_click_never_pays_a_spoken_penalty(self):
        pipe, answers, _speech, guard = _setup()
        guard.overdue = False
        pipe.declare("stages", CARD, HelpPenalty(0.5, {GradeSource.SPOKEN}, "spoken"))
        answers.choice = 1.0

        decision = _decide(pipe)

        assert decision.final == EASE_GOOD and decision.graded.score == 1.0

    def test_a_hint_costs_a_typed_answer(self):
        pipe, answers, _speech, guard = _setup()
        guard.overdue = False
        hint = HelpPenalty(0.2, {GradeSource.TYPED, GradeSource.SPOKEN}, "hint")
        pipe.declare("stages", CARD, hint)
        answers.typed = 1.0

        decision = _decide(pipe)

        assert decision.final == EASE_GOOD
        assert decision.graded.score == pytest.approx(0.8)


@pytest.mark.parametrize(
    ("typed", "choice", "coverage"),
    [(1.0, None, None), (None, 1.0, None), (None, None, 0.9), (1.0, None, 0.9)],
)
class TestOneMeasurementStands:
    def test_only_the_last_measurement_is_not_replaced(self, typed, choice, coverage):
        pipe, answers, speech, _guard = _setup()
        answers.typed, answers.choice, speech.coverage = typed, choice, coverage

        decision = _decide(pipe)

        measured = [step for step in decision.steps if step.measured]
        standing = [step for step in measured if decision.replaced_by(step) is None]
        assert standing == [measured[-1]] == [decision.graded]
