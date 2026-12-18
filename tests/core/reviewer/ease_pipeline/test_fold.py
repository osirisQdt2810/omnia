"""The pure fold (ADR-094, ADR-104): the last measured grade wins, rules fold over the ease."""

from __future__ import annotations

import copy
import pickle
import types

import pytest

from omnia.core.reviewer.ease_pipeline import (
    AdjustedScore,
    AdjustmentCombiner,
    DifficultyReward,
    EaseDecision,
    EaseStep,
    GradeSource,
    HelpPenalty,
    MeasuredEase,
    fold_ease,
    trace_ease,
)
from omnia.core.reviewer.ease_pipeline.fold.folder import _Entry

TYPED = GradeSource.TYPED
SPOKEN = GradeSource.SPOKEN


def _grader(priority: int, plugin_id: str, fn) -> _Entry:
    return _Entry(priority, plugin_id, lambda c, e, *, apply=True: fn(c, e))


def _rule(priority: int, plugin_id: str, fn) -> _Entry:
    return _Entry(priority, plugin_id, lambda c, e, *, apply=True: fn(c, e), rule=True)


class TestTheLastMeasuredGradeWins:
    """ADR-104: the order is a pipeline; each grader that measured replaces the grade so far."""

    def test_the_lower_of_two_measuring_graders_wins(self):
        decision = trace_ease(
            object(),
            3,
            [
                _grader(100, "typed", lambda c, e: MeasuredEase(4, 1.0, TYPED)),
                _grader(105, "spoken", lambda c, e: MeasuredEase(1, 0.0, SPOKEN)),
            ],
        )

        assert decision.final == 1 and decision.source is SPOKEN
        assert decision.graded == EaseStep("spoken", 4, 1, True, 0.0, SPOKEN)
        assert decision.decided_by.plugin_id == "spoken"

    def test_each_grader_is_handed_the_grade_so_far(self):
        seen: list = []

        def spoken(_card, ease):
            seen.append(ease)
            return MeasuredEase(2, 0.6, SPOKEN)

        trace_ease(
            object(),
            3,
            [
                _grader(100, "typed", lambda c, e: MeasuredEase(4, 1.0, TYPED)),
                _grader(105, "spoken", spoken),
            ],
        )

        [ease] = seen
        assert (int(ease), ease.source) == (4, TYPED)

    def test_a_lower_grader_that_measured_nothing_leaves_the_upper_grade(self):
        decision = trace_ease(
            object(),
            3,
            [
                _grader(100, "typed", lambda c, e: MeasuredEase(4, 1.0, TYPED)),
                _grader(105, "spoken", lambda c, e: None),
            ],
        )

        assert decision.final == 4 and decision.graded.plugin_id == "typed"
        assert decision.replaced_by(decision.graded) is None

    def test_three_graders_one_overrides_the_next(self):
        decision = trace_ease(
            object(),
            3,
            [
                _grader(100, "a", lambda c, e: MeasuredEase(4, 1.0, TYPED)),
                _grader(105, "b", lambda c, e: MeasuredEase(2, 0.6, SPOKEN)),
                _grader(110, "c", lambda c, e: MeasuredEase(3, 0.8, TYPED)),
            ],
        )

        a, b, c = decision.steps
        assert decision.final == 3 and decision.graded is c
        assert decision.replaced_by(a) is b and decision.replaced_by(b) is c
        assert decision.replaced_by(c) is None

    def test_a_later_grader_measures_when_the_first_measured_nothing(self):
        decision = trace_ease(
            object(),
            3,
            [
                _grader(100, "typed", lambda c, e: None),
                _grader(105, "spoken", lambda c, e: MeasuredEase(2, 0.6, SPOKEN)),
            ],
        )

        assert decision.final == 2
        assert decision.source is SPOKEN

    def test_with_nothing_measured_the_press_stands(self):
        decision = trace_ease(object(), 3, [_grader(100, "typed", lambda c, e: None)])

        assert decision.final == 3 and decision.steps == ()
        assert decision.graded is None and decision.source is GradeSource.BUTTON

    def test_a_grader_returning_a_plain_ease_measured_nothing(self):
        # A plain ease is not a measurement: the later grader's replaces it.
        decision = trace_ease(
            object(),
            3,
            [
                _grader(100, "a", lambda c, e: 2),
                _grader(105, "b", lambda c, e: MeasuredEase(4, 1.0, TYPED)),
            ],
        )

        assert decision.final == 4 and decision.graded.plugin_id == "b"


class TestRules:
    def test_a_rule_folds_over_a_measured_grade_and_sees_its_source(self):
        seen: list = []

        def guard(_card, ease):
            seen.append(ease)
            return 2

        decision = trace_ease(
            object(),
            3,
            [
                _grader(100, "typed", lambda c, e: MeasuredEase(3, 0.9, TYPED)),
                _rule(200, "guard", guard),
            ],
        )

        [ease] = seen
        assert isinstance(ease, MeasuredEase)
        assert (int(ease), ease.score, ease.source) == (3, 0.9, TYPED)
        assert decision.final == 2
        assert decision.decided_by == EaseStep("guard", 3, 2, False)
        assert decision.source is TYPED  # still read off the typed answer

    def test_a_rule_folds_over_a_press(self):
        decision = trace_ease(object(), 4, [_rule(200, "guard", lambda c, e: 2)])

        assert decision.final == 2 and decision.source is GradeSource.BUTTON

    def test_a_rule_before_a_grader_is_replaced_by_its_measurement(self):
        # Moved first, a rule caps the press; the grader's measured grade then replaces it.
        decision = trace_ease(
            object(),
            3,
            [
                _rule(50, "guard", lambda c, e: 2),
                _grader(100, "typed", lambda c, e: MeasuredEase(3, 1.0, TYPED)),
            ],
        )

        assert decision.final == 3
        assert decision.decided_by.plugin_id == "typed"

    def test_a_rule_handing_back_the_press_decided_nothing(self):
        decision = trace_ease(object(), 2, [_rule(200, "guard", lambda c, e: 2)])

        assert decision.steps == (EaseStep("guard", 2, 2, False),)
        assert decision.decided_by is None

    def test_handing_back_the_measurement_received_is_not_credited(self):
        decision = trace_ease(
            object(),
            3,
            [
                _grader(100, "typed", lambda c, e: MeasuredEase(3, 0.9, TYPED)),
                _rule(200, "guard", lambda c, e: e),
            ],
        )

        assert decision.steps[1] == EaseStep("guard", 3, 3, False)
        assert decision.decided_by == EaseStep("typed", 3, 3, True, 0.9, TYPED)


class TestClampAndApply:
    def test_results_are_clamped(self):
        assert fold_ease(object(), 1, [_rule(1, "x", lambda c, e: 99)]) == 4
        assert fold_ease(object(), 1, [_rule(1, "x", lambda c, e: -5)]) == 1

    def test_a_measured_grade_is_clamped_to_the_button_count(self):
        decision = trace_ease(
            object(),
            1,
            [_grader(1, "x", lambda c, e: MeasuredEase(4, 1.0, TYPED))],
            ease_max=3,
        )

        assert decision.final == 3 and type(decision.final) is int
        assert decision.steps == (EaseStep("x", 1, 3, True, 1.0, TYPED),)

    @pytest.mark.parametrize("apply", [True, False])
    def test_apply_reaches_every_entry(self, apply):
        seen: list = []

        def grader(card, ease, *, apply):
            seen.append(apply)

        trace_ease(object(), 3, [_Entry(1, "g", grader)], apply=apply)

        assert seen == [apply]


class TestARaisingEntry:
    def test_it_is_skipped_and_the_next_one_grades(self):
        def broken(_card, _ease):
            raise RuntimeError("boom")

        decision = trace_ease(
            object(),
            3,
            [
                _grader(100, "broken", broken),
                _grader(105, "spoken", lambda c, e: MeasuredEase(2, 0.5, SPOKEN)),
            ],
        )

        assert decision.final == 2 and decision.graded.plugin_id == "spoken"

    def test_a_raising_rule_leaves_the_grade(self):
        def broken(_card, _ease):
            raise RuntimeError("boom")

        assert fold_ease(object(), 3, [_rule(200, "broken", broken)]) == 3


class TestTheDecision:
    def test_it_names_the_card_and_its_steps(self):
        decision = trace_ease(
            types.SimpleNamespace(id=7), 3, [_rule(200, "guard", lambda c, e: 2)]
        )

        assert decision == EaseDecision(7, 3, 2, (EaseStep("guard", 3, 2, False),))

    def test_a_card_without_an_id(self):
        assert trace_ease(object(), 3, []).card_id is None

    def test_the_last_step_that_changed_the_ease_decided(self):
        decision = trace_ease(
            object(),
            3,
            [_rule(100, "a", lambda c, e: 2), _rule(200, "b", lambda c, e: 2)],
        )

        assert decision.decided_by == EaseStep("a", 3, 2, False)

    def test_a_measurement_that_agrees_with_the_press_still_decided(self):
        decision = trace_ease(
            object(), 3, [_grader(1, "typed", lambda c, e: MeasuredEase(3, 1.0, TYPED))]
        )

        assert decision.decided_by == EaseStep("typed", 3, 3, True, 1.0, TYPED)


class TestMeasuredEaseIsAnInt:
    """The score and the source ride along; everything else still sees the ease."""

    def test_it_compares_hashes_and_formats_as_its_ease(self):
        measured = MeasuredEase(3, 0.85, TYPED)

        assert isinstance(measured, int)
        assert measured == 3 and hash(measured) == hash(3)
        assert f"{measured}" == "3" and int(measured) == 3

    def test_arithmetic_gives_a_plain_int(self):
        assert type(MeasuredEase(3, 0.85, TYPED) - 1) is int

    def test_it_carries_its_score_clamped_and_its_source(self):
        assert MeasuredEase(3, 1.7, TYPED).score == 1.0
        assert MeasuredEase(1, -2, "spoken").source is SPOKEN

    def test_a_copy_and_a_pickle_keep_the_score_and_source(self):
        measured = MeasuredEase(2, 0.5, GradeSource.CHOICE)

        for twin in (copy.copy(measured), pickle.loads(pickle.dumps(measured))):
            assert (twin.score, twin.source) == (0.5, GradeSource.CHOICE)

    def test_its_repr_names_the_source(self):
        assert repr(MeasuredEase(2, 0.5, TYPED)) == (
            "MeasuredEase(2, score=0.5, source=typed)"
        )


class TestANamedRawScore:
    """A grader may name the score before its deductions ("correct 100% − …")."""

    def test_the_step_says_it(self):
        measured = MeasuredEase(
            3, 0.875, SPOKEN, 1.0, (("speed", 0.125),), raw_label="correct"
        )
        decision = trace_ease(
            object(), 1, [_grader(105, "voice_answer", lambda c, e: measured)]
        )

        assert decision.steps[0].words() == "correct 100% − speed 12.5% = 87.5% · Good"

    def test_a_copy_and_a_pickle_keep_it(self):
        measured = MeasuredEase(3, 0.9, SPOKEN, raw_label="correct")

        for twin in (copy.copy(measured), pickle.loads(pickle.dumps(measured))):
            assert twin.raw_label == "correct"


class TestAnAdjustedScore:
    """A score the showing adjusted: its adjustments, then only its final score (ADR-112)."""

    def _adjusted(self, score: float) -> AdjustedScore:
        return AdjustmentCombiner().adjust(
            score,
            [
                HelpPenalty(0.05, {SPOKEN}, "hint"),
                DifficultyReward(0.5, {SPOKEN}, "Level 2"),
            ],
        )

    def test_the_step_says_the_whole_chain(self):
        adjusted = self._adjusted(0.8)
        measured = MeasuredEase(3, adjusted.final, SPOKEN, adjusted=adjusted)
        decision = trace_ease(
            object(), 1, [_grader(105, "voice", lambda c, e: measured)]
        )

        (step,) = decision.steps
        assert step.adjusted is adjusted
        assert step.adjustment_words() == ("penalty (hint −5%) · reward (Level 2 +50%)")
        assert step.words() == "88% · Good"

    def test_no_score_in_between_is_shown(self):
        adjusted = self._adjusted(0.8)
        measured = MeasuredEase(
            3, adjusted.final, SPOKEN, 1.0, (("speed", 0.2),), "correct", adjusted
        )
        decision = trace_ease(
            object(), 1, [_grader(105, "voice", lambda c, e: measured)]
        )

        assert decision.steps[0].words() == "88% · Good"

    def test_nothing_adjusted_reads_as_before(self):
        measured = MeasuredEase(3, 0.8, SPOKEN, adjusted=AdjustedScore.unchanged(0.8))
        decision = trace_ease(
            object(), 1, [_grader(105, "voice", lambda c, e: measured)]
        )

        assert decision.steps[0].words() == "80% · Good"
        assert decision.steps[0].adjustment_words() == ""

    def test_a_copy_and_a_pickle_keep_it(self):
        measured = MeasuredEase(3, 0.88, SPOKEN, adjusted=self._adjusted(0.8))

        for twin in (copy.copy(measured), pickle.loads(pickle.dumps(measured))):
            assert twin.adjusted == measured.adjusted
