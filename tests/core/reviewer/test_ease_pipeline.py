"""Tests for the reviewer ease pipeline (pure fold + the single _answerCard wrap)."""

from __future__ import annotations

import types

from omnia.core.reviewer.ease_pipeline import (
    EaseDecision,
    EasePipeline,
    EaseStep,
    GraderStatus,
    MeasuredEase,
    _Entry,
    fold_ease,
    trace_ease,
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

    def test_answer_card_clamps_to_scheduler_button_count(self, monkeypatch):
        import aqt
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.add_transformer("force_easy", lambda c, e: 4, priority=10)
        # A (re)learning card exposes only 3 answer buttons; the pipeline asks the scheduler
        # through anki_compat's one shim, which reads mw.
        monkeypatch.setattr(
            aqt,
            "mw",
            types.SimpleNamespace(
                col=types.SimpleNamespace(
                    sched=types.SimpleNamespace(answerButtons=lambda card: 3)
                )
            ),
        )
        p.install()
        try:
            r = Reviewer(card=object())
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

        staged = {"score": MeasuredEase(1, 0.0)}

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


def _status(plugin_id: str, **kw) -> GraderStatus:
    return GraderStatus(plugin_id, plugin_id.title(), plugin_id, "on", **kw)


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


class TestGraderStatus:
    def test_it_hashes_with_intervals_and_equal_statuses_hash_alike(self):
        status = _status("guard", intervals=((2, 12 * 86_400),))
        twin = _status("guard", intervals=((2, 12 * 86_400),))
        assert status == twin and hash(status) == hash(twin)
        assert len({status, twin, _status("guard")}) == 2

    def test_intervals_read_by_ease_in_a_fresh_dict(self):
        status = _status("guard", intervals=((2, 12 * 86_400),))
        read = status.intervals_by_ease()
        assert read == {2: 12 * 86_400}
        read[3] = 1  # the caller's copy; the status is unchanged
        assert status.intervals_by_ease() == {2: 12 * 86_400}
        assert _status("flip").intervals_by_ease() == {}


class TestDescribers:
    def test_describe_all_lists_in_priority_order(self):
        p = EasePipeline()
        p.add_describer("guard", lambda c: _status("guard"), priority=200)
        p.add_describer("flip", lambda c: _status("flip"), priority=0)
        p.add_describer("typed", lambda c: _status("typed"), priority=100)
        assert [s.plugin_id for s in p.describe_all(object())] == [
            "flip",
            "typed",
            "guard",
        ]

    def test_a_describer_with_nothing_to_say_is_left_out(self):
        p = EasePipeline()
        p.add_describer("quiz", lambda c: None)
        p.add_describer("typed", lambda c: _status("typed"))
        assert [s.plugin_id for s in p.describe_all(object())] == ["typed"]

    def test_a_failing_describer_does_not_hide_the_others(self):
        def broken(_card):
            raise RuntimeError("boom")

        p = EasePipeline()
        p.add_describer("broken", broken, priority=1)
        p.add_describer("typed", lambda c: _status("typed"), priority=2)
        assert [s.plugin_id for s in p.describe_all(object())] == ["typed"]

    def test_remove_describer_is_safe_when_absent(self):
        p = EasePipeline()
        p.add_describer("typed", lambda c: _status("typed"))
        p.remove_describer("typed")
        p.remove_describer("typed")
        assert p.describe_all(object()) == []

    def test_describers_are_independent_of_transformers(self):
        # Auto Flip describes itself without rewriting any ease.
        p = EasePipeline()
        p.add_describer("flip", lambda c: _status("flip", presses=3))
        assert p.has_transformers() is False
        assert p.describe_all(object())[0].presses == 3


class TestStatusListeners:
    def test_announce_calls_every_listener(self):
        p = EasePipeline()
        calls: list = []
        p.add_status_listener("a", lambda: calls.append("a"))
        p.add_status_listener("b", lambda: calls.append("b"))
        p.announce_status_change()
        assert sorted(calls) == ["a", "b"]

    def test_a_failing_listener_does_not_stop_the_others(self):
        def broken():
            raise RuntimeError("boom")

        p = EasePipeline()
        calls: list = []
        p.add_status_listener("broken", broken)
        p.add_status_listener("ok", lambda: calls.append("ok"))
        p.announce_status_change()  # must not raise
        assert calls == ["ok"]

    def test_removed_listener_is_not_called(self):
        p = EasePipeline()
        calls: list = []
        p.add_status_listener("a", lambda: calls.append("a"))
        p.remove_status_listener("a")
        p.remove_status_listener("a")
        p.announce_status_change()
        assert calls == []


class TestLastDecision:
    """The wrap records the last REAL answer's trace, before Anki shows the next card."""

    def test_the_answer_is_recorded_before_the_next_card_shows(self, monkeypatch):
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.add_transformer("guard", lambda c, e: 2, priority=200)
        seen: list = []
        original = Reviewer._answerCard

        def answer(reviewer, ease):
            # Anki's own _answerCard shows the next question; that is what reads this.
            seen.append(p.last_decision)
            original(reviewer, ease)

        monkeypatch.setattr(Reviewer, "_answerCard", answer)
        p.install()
        try:
            reviewer = Reviewer(card=types.SimpleNamespace(id=5))
            reviewer._answerCard(3)
        finally:
            p.uninstall()
        assert reviewer.answered_with == [2]
        assert seen == [EaseDecision(5, 3, 2, (EaseStep("guard", 3, 2, False),))]

    def test_a_preview_is_never_recorded(self):
        p = EasePipeline()
        p.add_transformer("guard", lambda c, e: 2)
        p.decide(object(), 3, apply=False)
        p.compute_ease(object(), 3, apply=False)
        assert p.last_decision is None

    def test_a_key_pressed_on_the_question_side_is_not_an_answer(self):
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.install()
        try:
            reviewer = Reviewer(card=types.SimpleNamespace(id=5))
            reviewer.state = "question"
            reviewer._answerCard(3)
        finally:
            p.uninstall()
        assert p.last_decision is None

    def test_with_no_transformers_the_press_stands_and_is_recorded(self):
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.install()
        try:
            Reviewer(card=types.SimpleNamespace(id=9))._answerCard(4)
        finally:
            p.uninstall()
        assert p.last_decision == EaseDecision(9, 4, 4)

    def test_replaced_after_every_transformer_is_switched_off(self):
        # No "any transformers?" shortcut: the next answer is recorded, so the label never
        # reports a decision made by a transformer that is no longer there.
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.add_transformer("guard", lambda c, e: 2)
        p.install()
        try:
            Reviewer(card=types.SimpleNamespace(id=1))._answerCard(3)
            assert p.last_decision.decided_by is not None
            p.remove_transformer("guard")
            Reviewer(card=types.SimpleNamespace(id=2))._answerCard(3)
        finally:
            p.uninstall()
        assert p.last_decision == EaseDecision(2, 3, 3)

    def test_forgotten_when_the_reviewer_closes(self, gui_hooks):
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.install()
        try:
            Reviewer(card=types.SimpleNamespace(id=1))._answerCard(3)
            assert p.last_decision is not None
            gui_hooks.reviewer_will_end.fire()
            assert p.last_decision is None
        finally:
            p.uninstall()
        assert gui_hooks.reviewer_will_end.count() == 0  # uninstall unhooks


class TestScoreAdjusters:
    """ADR-092: a measuring grader folds every adjuster before it maps a score to a band."""

    def test_no_adjuster_leaves_the_score(self):
        assert EasePipeline().adjust_score(object(), 0.8) == 0.8

    def test_adjusters_fold_in_priority_order_and_clamp(self):
        pipeline = EasePipeline()
        pipeline.add_score_adjuster(
            "late", lambda card, score: score + 0.5, priority=200
        )
        pipeline.add_score_adjuster(
            "early", lambda card, score: score * 0.5, priority=100
        )

        # 0.8 * 0.5 = 0.4, then + 0.5 = 0.9; a sum past 1 would clamp to 1.
        assert pipeline.adjust_score(object(), 0.8) == 0.9
        assert pipeline.adjust_score(object(), 1.4) == 1.0

    def test_none_leaves_the_score_and_a_raising_adjuster_is_skipped(self):
        pipeline = EasePipeline()
        pipeline.add_score_adjuster("quiet", lambda card, score: None, priority=1)
        pipeline.add_score_adjuster("broken", lambda card, score: 1 / 0, priority=2)
        pipeline.add_score_adjuster("half", lambda card, score: score / 2, priority=3)

        assert pipeline.adjust_score(object(), 0.6) == 0.3

    def test_the_card_reaches_the_adjuster(self):
        pipeline = EasePipeline()
        seen = []
        pipeline.add_score_adjuster("spy", lambda card, score: seen.append(card))
        card = object()

        pipeline.adjust_score(card, 0.5)

        assert seen == [card]

    def test_remove_takes_it_out(self):
        pipeline = EasePipeline()
        pipeline.add_score_adjuster("half", lambda card, score: score / 2)
        pipeline.remove_score_adjuster("half")
        pipeline.remove_score_adjuster("absent")  # safe

        assert pipeline.adjust_score(object(), 0.6) == 0.6
