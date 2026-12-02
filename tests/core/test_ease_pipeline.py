"""Tests for the reviewer ease pipeline (pure fold + the single _answerCard wrap)."""

from __future__ import annotations

from omnia.core.reviewer.ease_pipeline import (
    EasePipeline,
    MeasuredEase,
    _Entry,
    fold_ease,
)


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
    """A grade read off the answer is not overridden by a rule of thumb."""

    def _guard(self, ease=2):
        return _Entry(200, "guard", lambda c, e: ease, yields_to_measured=True)

    def test_a_rule_of_thumb_leaves_a_measured_grade_alone(self):
        entries = sorted(
            [_Entry(100, "typed", lambda c, e: MeasuredEase(4)), self._guard()]
        )
        assert fold_ease(object(), 3, entries) == 4

    def test_it_still_applies_to_a_grade_nothing_measured(self):
        # A button press, or Auto Flip's Good on a card with no typing box.
        entries = sorted([_Entry(100, "typed", lambda c, e: None), self._guard()])
        assert fold_ease(object(), 3, entries) == 2

    def test_a_plain_int_is_not_a_measurement(self):
        entries = sorted([_Entry(100, "typed", lambda c, e: 4), self._guard()])
        assert fold_ease(object(), 3, entries) == 2

    def test_a_transformer_that_does_not_yield_still_runs(self):
        entries = sorted(
            [
                _Entry(100, "typed", lambda c, e: MeasuredEase(4)),
                _Entry(200, "other", lambda c, e: 3),
            ]
        )
        assert fold_ease(object(), 1, entries) == 3

    def test_the_measurement_holds_for_every_later_rule(self):
        # Overridden by a non-yielding transformer, the answer was still measured.
        entries = sorted(
            [
                _Entry(100, "typed", lambda c, e: MeasuredEase(4)),
                _Entry(150, "other", lambda c, e: 3),
                self._guard(),
            ]
        )
        assert fold_ease(object(), 1, entries) == 3

    def test_a_measured_grade_is_still_clamped(self):
        entries = [_Entry(100, "typed", lambda c, e: MeasuredEase(4))]
        assert fold_ease(object(), 1, entries, ease_max=3) == 3

    def test_registration_marks_the_rule_and_defaults_to_not_yielding(self):
        p = EasePipeline()
        p.add_transformer("typed", lambda c, e: MeasuredEase(4), priority=100)
        p.add_transformer(
            "guard", lambda c, e: 2, priority=200, yields_to_measured=True
        )
        assert p.compute_ease(object(), 3) == 4
        p.add_transformer("guard", lambda c, e: 2, priority=200)
        assert p.compute_ease(object(), 3) == 2


class TestEasePipeline:
    def test_add_remove_transformer(self):
        p = EasePipeline()
        assert p.has_transformers() is False
        p.add_transformer("x", lambda c, e: 2)
        assert p.has_transformers() is True
        assert p.compute_ease(object(), 4) == 2
        p.remove_transformer("x")
        assert p.has_transformers() is False
        assert p.compute_ease(object(), 4) == 4

    def test_install_wraps_answer_card_and_uninstall_restores(self):
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.add_transformer("force_hard", lambda c, e: 2, priority=10)
        p.install()
        try:
            r = Reviewer(card=object())
            r._answerCard(4)  # user pressed Easy; transformer forces Hard(2)
            assert r.answered_with == [2]
        finally:
            p.uninstall()

        r2 = Reviewer(card=object())
        r2._answerCard(4)
        assert r2.answered_with == [4]  # original behavior restored

    def test_answer_card_clamps_to_scheduler_button_count(self):
        import types

        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.add_transformer("force_easy", lambda c, e: 4, priority=10)
        p.install()
        try:
            r = Reviewer(card=object())
            # A (re)learning card exposes only 3 answer buttons.
            r.mw = types.SimpleNamespace(
                col=types.SimpleNamespace(
                    sched=types.SimpleNamespace(answerButtons=lambda card: 3)
                )
            )
            r._answerCard(
                1
            )  # transformer forces Easy(4) -> clamped to 3 (no Easy button)
            assert r.answered_with == [3]
        finally:
            p.uninstall()

    def test_a_press_on_the_question_side_leaves_a_staged_grade_for_the_answer(self):
        # A template reports its quiz score while its question is still showing; an answer key
        # pressed before the card flips reaches _answerCard, which Anki ignores there. That press
        # must not use up the score: the real answer after the flip is the one it grades.
        from aqt.reviewer import Reviewer

        staged = {"score": MeasuredEase(1)}

        def consume(card, ease, *, apply=True):
            return staged.pop("score", None) if apply else staged.get("score")

        p = EasePipeline()
        p.add_transformer("template_score", consume, priority=110)
        p.install()
        try:
            r = Reviewer(card=object())
            r.state = "question"
            r._answerCard(3)  # passed on untouched; Anki itself ignores it
            r.state = "answer"
            r._answerCard(3)
            assert r.answered_with == [3, 1]
        finally:
            p.uninstall()

    def test_install_is_idempotent(self):
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.install()
        p.install()
        try:
            r = Reviewer(card=object())
            r._answerCard(3)
            assert r.answered_with == [
                3
            ]  # no transformers -> unchanged, not double-wrapped
        finally:
            p.uninstall()
