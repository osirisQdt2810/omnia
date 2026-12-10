"""The pure fold: priority order, clamping, measured grades and the trace."""

from __future__ import annotations

import types

from omnia.core.reviewer.ease_pipeline import (
    EaseDecision,
    EaseStep,
    MeasuredEase,
    fold_ease,
    trace_ease,
)
from omnia.core.reviewer.ease_pipeline.fold import _Entry


class TestFoldEase:
    def test_fold_passes_through_when_no_transformers(self):
        assert fold_ease(object(), 3, []) == 3

    def test_fold_applies_in_priority_order(self):
        # earlier (lower priority) sets 4, later (higher priority) caps to 2 -> 2 wins
        entries = sorted(
            [
                _Entry(200, "guard", lambda c, e: 2),
                _Entry(100, "typed", lambda c, e: 4),
            ]
        )
        assert fold_ease(object(), 1, entries) == 2

    def test_fold_skips_none_results(self):
        entries = sorted(
            [
                _Entry(100, "typed", lambda c, e: 4),
                _Entry(200, "guard", lambda c, e: None),  # not overdue -> no change
            ]
        )
        assert fold_ease(object(), 1, entries) == 4

    def test_fold_clamps_out_of_range(self):
        entries = [_Entry(100, "x", lambda c, e: 99)]
        assert fold_ease(object(), 1, entries) == 4
        entries = [_Entry(100, "x", lambda c, e: -5)]
        assert fold_ease(object(), 1, entries) == 1

    def test_fold_clamps_to_answer_button_count(self):
        # Learning/relearning cards show only 3 buttons; a transformer returning Easy(4)
        # must clamp to the card's actual button count so it doesn't mis-schedule.
        entries = [_Entry(100, "x", lambda c, e: 4)]
        assert fold_ease(object(), 1, entries, ease_max=3) == 3


class TestMeasuredGrades:
    """A measured grade is an ordinary step of the fold: later transformers still run."""

    def test_a_later_transformer_still_runs(self):
        entries = sorted(
            [
                _Entry(100, "typed", lambda c, e: MeasuredEase(4, 1.0)),
                _Entry(200, "other", lambda c, e: 3),
            ]
        )
        assert fold_ease(object(), 1, entries) == 3

    def test_a_measured_grade_is_still_clamped(self):
        entries = [_Entry(100, "typed", lambda c, e: MeasuredEase(4, 1.0))]
        assert fold_ease(object(), 1, entries, ease_max=3) == 3


class TestMeasuredEaseIsAnInt:
    """The score rides along; everything else still sees the ease."""

    def test_it_compares_hashes_and_formats_as_its_ease(self):
        measured = MeasuredEase(3, 0.85)

        assert isinstance(measured, int)
        assert measured == 3 and hash(measured) == hash(3)
        assert {measured: "x"}[3] == "x"
        assert f"{measured}" == "3" and int(measured) == 3

    def test_arithmetic_gives_a_plain_int(self):
        assert type(MeasuredEase(3, 0.85) - 1) is int

    def test_it_carries_its_score_clamped_to_0_1(self):
        assert MeasuredEase(3, 0.85).score == 0.85
        assert MeasuredEase(3, 1.7).score == 1.0
        assert MeasuredEase(1, -2).score == 0.0

    def test_a_copy_and_a_pickle_keep_the_score(self):
        import copy
        import pickle

        measured = MeasuredEase(2, 0.5)

        assert copy.copy(measured).score == 0.5
        assert pickle.loads(pickle.dumps(measured)).score == 0.5


class TestTheFoldHandsTheMeasurementOn:
    def test_a_later_transformer_sees_the_measured_ease_and_its_score(self):
        seen: list = []

        def later(card, ease):
            seen.append(ease)

        trace_ease(
            object(),
            3,
            sorted(
                [
                    _Entry(100, "typed", lambda c, e: MeasuredEase(4, 0.9)),
                    _Entry(200, "rule", later),
                ]
            ),
            ease_max=3,
        )

        [ease] = seen
        assert isinstance(ease, MeasuredEase)
        assert (int(ease), ease.score) == (3, 0.9)  # clamped, score kept

    def test_a_plain_int_after_it_replaces_the_measurement(self):
        seen: list = []
        entries = sorted(
            [
                _Entry(100, "typed", lambda c, e: MeasuredEase(4, 0.9)),
                _Entry(150, "other", lambda c, e: 2),
                _Entry(200, "rule", lambda c, e: seen.append(e)),
            ]
        )

        trace_ease(object(), 3, entries)

        assert seen == [2] and not isinstance(seen[0], MeasuredEase)

    def test_the_step_records_the_score_and_the_decision_is_a_plain_int(self):
        decision = trace_ease(
            object(), 3, [_Entry(100, "typed", lambda c, e: MeasuredEase(2, 0.4))]
        )

        assert decision.steps == (EaseStep("typed", 3, 2, True, 0.4),)
        assert type(decision.final) is int


class TestTraceEase:
    """Every fold is traced: who spoke, from what to what, and who stepped aside."""

    def test_records_only_the_transformers_that_returned_an_ease(self):
        entries = sorted(
            [
                _Entry(100, "typed", lambda c, e: None),
                _Entry(200, "guard", lambda c, e: 2),
            ]
        )
        decision = trace_ease(types.SimpleNamespace(id=7), 3, entries)
        assert decision == EaseDecision(7, 3, 2, (EaseStep("guard", 3, 2, False),))
        assert decision.decided_by == EaseStep("guard", 3, 2, False)

    def test_a_rule_handing_back_the_press_decided_nothing(self):
        # A Hard pressed on an overdue card is the learner's Hard, not "Hard by Overdue Guard".
        entries = [_Entry(200, "guard", lambda c, e: 2)]
        decision = trace_ease(object(), 2, entries)
        assert decision.steps == (EaseStep("guard", 2, 2, False),)
        assert decision.decided_by is None

    def test_a_measurement_that_agrees_with_the_press_still_decided(self):
        decision = trace_ease(
            object(), 3, [_Entry(100, "typed", lambda c, e: MeasuredEase(3, 1.0))]
        )
        assert decision.decided_by == EaseStep("typed", 3, 3, True, 1.0)

    def test_handing_back_the_measurement_received_is_not_credited(self):
        # A later rule returning the very MeasuredEase it was handed measured nothing: the
        # grade is still the measuring grader's.
        entries = sorted(
            [
                _Entry(100, "typed", lambda c, e: MeasuredEase(3, 0.9)),
                _Entry(200, "guard", lambda c, e: e),
            ]
        )
        decision = trace_ease(object(), 3, entries)
        assert decision.steps[1] == EaseStep("guard", 3, 3, False)
        assert decision.decided_by == EaseStep("typed", 3, 3, True, 0.9)

    def test_a_new_measurement_after_another_is_credited(self):
        entries = sorted(
            [
                _Entry(100, "typed", lambda c, e: MeasuredEase(3, 0.9)),
                _Entry(150, "quiz", lambda c, e: MeasuredEase(int(e), 0.5)),
            ]
        )
        decision = trace_ease(object(), 3, entries)
        assert decision.decided_by == EaseStep("quiz", 3, 3, True, 0.5)

    def test_the_last_step_that_changed_the_ease_decided(self):
        entries = sorted(
            [
                _Entry(100, "a", lambda c, e: 2),
                _Entry(200, "b", lambda c, e: 2),  # agrees, changes nothing
            ]
        )
        assert trace_ease(object(), 3, entries).decided_by == EaseStep("a", 3, 2, False)

    def test_no_step_when_nothing_spoke(self):
        decision = trace_ease(object(), 3, [_Entry(100, "x", lambda c, e: None)])
        assert decision.final == 3 and decision.steps == ()
        assert decision.decided_by is None
        assert decision.card_id is None  # a card without an id

    def test_the_step_records_the_clamped_ease(self):
        decision = trace_ease(object(), 1, [_Entry(1, "x", lambda c, e: 4)], ease_max=3)
        assert decision.steps == (EaseStep("x", 1, 3, False),)

    def test_fold_ease_is_the_traces_final(self):
        entries = [_Entry(100, "x", lambda c, e: 2)]
        assert fold_ease(object(), 4, entries) == trace_ease(object(), 4, entries).final
