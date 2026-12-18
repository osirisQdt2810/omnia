"""The Anki glue of the ease pipeline: registration, the single _answerCard wrap, describers."""

from __future__ import annotations

import types

import pytest

from omnia.core.reviewer.ease_pipeline import (
    DifficultyReward,
    EaseDecision,
    EasePipeline,
    EaseStep,
    GraderStatus,
    GradeSource,
    HelpPenalty,
    MeasuredEase,
)


def _status(plugin_id: str, **kw) -> GraderStatus:
    return GraderStatus(plugin_id, plugin_id.title(), plugin_id, "on", **kw)


class TestEasePipeline:
    def test_add_remove_transformer(self):
        p = EasePipeline()
        assert p.has_transformers() is False
        p.add_transformer("x", lambda c, e, **_: 2)
        assert p.has_transformers() is True
        assert p.compute_ease(object(), 4) == 2
        p.remove_transformer("x")
        assert p.has_transformers() is False
        assert p.compute_ease(object(), 4) == 4

    def test_install_wraps_answer_card_and_uninstall_restores(self):
        from aqt.reviewer import Reviewer

        p = EasePipeline()
        p.add_transformer("force_hard", lambda c, e, **_: 2, priority=10)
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
        p.add_transformer("force_easy", lambda c, e, **_: 4, priority=10)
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

        staged = {"score": MeasuredEase(1, 0.0, GradeSource.CHOICE)}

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
        p.add_transformer("guard", lambda c, e, **_: 2, priority=200)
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
        p.add_transformer("guard", lambda c, e, **_: 2)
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
        p.add_transformer("guard", lambda c, e, **_: 2)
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


class TestAdjustments:
    """A feature declares penalties and rewards for the showing; each grader adjusts its own."""

    HINT = HelpPenalty(0.2, {GradeSource.TYPED, GradeSource.SPOKEN}, "hint")
    REWARD = DifficultyReward(
        0.5, {GradeSource.TYPED, GradeSource.CHOICE, GradeSource.SPOKEN}, "Level 2"
    )

    def test_nothing_declared_leaves_the_score(self):
        p = EasePipeline()

        adjusted = p.adjust(types.SimpleNamespace(id=1, reps=0), GradeSource.TYPED, 0.8)

        assert adjusted.final == 0.8 and adjusted.steps == ()

    def test_declared_for_the_card_on_screen_and_read_back(self):
        p = EasePipeline()
        card = types.SimpleNamespace(id=1, reps=4)

        p.declare("stages", card, self.HINT)

        assert p.adjust(card, GradeSource.TYPED, 1.0).final == 0.8
        next_showing = types.SimpleNamespace(id=1, reps=5)
        assert p.adjust(next_showing, GradeSource.TYPED, 1.0).final == 1.0

    def test_each_source_takes_only_its_own(self):
        p = EasePipeline()
        card = types.SimpleNamespace(id=1, reps=0)
        p.declare("stages", card, self.HINT)
        p.declare("stages", card, self.REWARD)

        assert p.adjust(card, GradeSource.CHOICE, 0.0).final == 0.5
        assert p.adjust(card, GradeSource.SPOKEN, 0.0).final == 0.5
        assert p.adjust(card, GradeSource.SPOKEN, 1.0).final == pytest.approx(0.9)
        assert p.adjust(card, GradeSource.BUTTON, 0.3).final == 0.3

    def test_two_declarers_combine_and_a_withdrawal_drops_one(self):
        p = EasePipeline()
        card = types.SimpleNamespace(id=1, reps=0)
        p.declare("a", card, HelpPenalty(0.1, {GradeSource.TYPED}, "a"))
        p.declare("b", card, HelpPenalty(0.1, {GradeSource.TYPED}, "b"))

        assert p.adjust(card, GradeSource.TYPED, 1.0).penalty == pytest.approx(0.19)
        p.withdraw("a")
        assert p.adjust(card, GradeSource.TYPED, 1.0).penalty == pytest.approx(0.1)

    def test_a_question_shown_keeps_only_its_own_showing(self, gui_hooks):
        p = EasePipeline()
        old = types.SimpleNamespace(id=1, reps=0)
        new = types.SimpleNamespace(id=2, reps=0)
        p.declare("stages", old, self.HINT)
        p.declare("other", new, HelpPenalty(0.3, {GradeSource.TYPED}, "other"))
        p.install()
        try:
            gui_hooks.reviewer_did_show_question.fire(new)

            assert p.adjust(old, GradeSource.TYPED, 1.0).final == 1.0
            assert p.adjust(new, GradeSource.TYPED, 1.0).final == 0.7
            gui_hooks.reviewer_will_end.fire()
            assert p.adjust(new, GradeSource.TYPED, 1.0).final == 1.0
        finally:
            p.uninstall()


class TestOrderOverrides:
    """The learner's order (Grading Status writes it; the pipeline never reads where)."""

    @staticmethod
    def _graders() -> EasePipeline:
        p = EasePipeline()
        p.add_transformer(
            "typed",
            lambda c, e, **_: MeasuredEase(4, 1.0, GradeSource.TYPED),
            100,
            measures=frozenset({GradeSource.TYPED}),
            describer=lambda c: _status("typed"),
        )
        p.add_transformer(
            "spoken",
            lambda c, e, **_: MeasuredEase(2, 0.5, GradeSource.SPOKEN),
            105,
            measures=frozenset({GradeSource.SPOKEN}),
            describer=lambda c: _status("spoken"),
        )
        return p

    def test_by_default_the_registered_priorities_decide(self):
        # The last measuring grader (spoken, 105) wins (ADR-104).
        assert self._graders().compute_ease(object(), 3) == 2

    def test_an_override_changes_the_order_and_the_describers(self):
        p = self._graders()
        p.set_order_overrides({"spoken": 90})

        assert p.compute_ease(object(), 3) == 4
        assert [s.plugin_id for s in p.describe_all(object())] == ["spoken", "typed"]
        assert p.order_overrides() == {"spoken": 90}

    def test_an_id_not_registered_yet_is_used_once_it_registers(self):
        p = EasePipeline()
        p.set_order_overrides({"late": 1})
        p.add_transformer("early", lambda c, e, **_: MeasuredEase(4, 1.0, "typed"), 10)
        p.add_transformer("late", lambda c, e, **_: MeasuredEase(1, 0.0, "typed"), 200)

        assert (
            p.compute_ease(object(), 3) == 4
        )  # "late" runs first, "early" replaces it

    def test_an_empty_map_restores_the_defaults(self):
        p = self._graders()
        p.set_order_overrides({"spoken": 90})
        p.set_order_overrides({})

        assert p.compute_ease(object(), 3) == 2

    def test_entries_that_are_not_whole_numbers_are_ignored(self):
        p = self._graders()
        p.set_order_overrides({"spoken": "first", "typed": True})

        assert p.compute_ease(object(), 3) == 2
        assert p.order_overrides() == {}

    def test_a_note_type_with_its_own_order_flips_only_its_cards(self, monkeypatch):
        from omnia.core.system import anki_compat

        p = self._graders()
        p.set_order_overrides({}, {"77": {"spoken": 90}})
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda card: card.ntid)

        assert p.compute_ease(types.SimpleNamespace(ntid=77), 3) == 4
        assert p.compute_ease(types.SimpleNamespace(ntid=5), 3) == 2
        assert [
            s.plugin_id for s in p.grader_order(types.SimpleNamespace(ntid=77))
        ] == ["spoken", "typed"]

        p.set_order_overrides({})
        assert p.compute_ease(types.SimpleNamespace(ntid=77), 3) == 2

    def test_a_card_templates_order_wins_over_its_note_types(self, monkeypatch):
        from omnia.core.system import anki_compat

        p = self._graders()
        p.set_order_overrides(
            {"typed": 200},  # every note type: typed last, so typed (4) wins
            {"77": {"typed": 50}},  # the note type: typed first, spoken (2) wins
            {"77": {"mean2word": {"typed": 300}, "bad": "x"}, "junk": 1},
        )
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda card: card.ntid)
        monkeypatch.setattr(anki_compat, "card_template_name", lambda card: card.tpl)

        def card(ntid: int, tpl: str):
            return types.SimpleNamespace(ntid=ntid, tpl=tpl)

        assert p.compute_ease(card(77, "mean2word"), 3) == 4  # the template's own
        assert p.compute_ease(card(77, "word2mean"), 3) == 2  # the note type's
        assert p.compute_ease(card(5, "mean2word"), 3) == 4  # every note type's
        assert [s.plugin_id for s in p.grader_order(card(77, "mean2word"))] == [
            "spoken",
            "typed",
        ]

    def test_a_card_whose_template_cannot_be_read_uses_its_note_types(
        self, monkeypatch
    ):
        from omnia.core.system import anki_compat

        p = self._graders()
        p.set_order_overrides({}, {}, {"77": {"mean2word": {"typed": 300}}})
        monkeypatch.setattr(anki_compat, "card_note_type_id", lambda card: 77)

        assert p.compute_ease(types.SimpleNamespace(), 3) == 2
