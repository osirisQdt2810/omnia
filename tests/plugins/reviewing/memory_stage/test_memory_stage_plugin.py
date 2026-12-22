"""The plugin glue: the identity payload, grading nothing, answer handling, enable/disable."""

from __future__ import annotations

import types
from pathlib import Path

import pytest

from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.memory_stage import MemoryStagePlugin
from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
from omnia.plugins.reviewing.memory_stage.relations.sweeper import MARK_KEY
from tests.plugins.reviewing.memory_stage.memory_stage_fakes import (
    NOW,
    TODAY,
    FakeCollection,
)

_NOTE_TYPES = {
    "Vocab": {
        "enabled": True,
        "templates": {"Synonym": {"unlocks_after": "Typed"}},
    }
}


class _Config:
    """The two ConfigRepository calls the plugin makes, plus the enable flag."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.section: dict = {}
        self.writes: list = []

    def is_enabled(self, _plugin_id: str) -> bool:
        return self.enabled

    def raw_section(self, _plugin_id: str) -> dict:
        return dict(self.section)

    def update_section(self, plugin_id: str, values: dict) -> None:
        self.writes.append((plugin_id, values))
        self.section.update(values)


def _ctx(**settings) -> types.SimpleNamespace:
    web = WebInjector()
    return types.SimpleNamespace(
        settings=MemoryStageSettings.parse_obj({"note_types": _NOTE_TYPES, **settings}),
        log=__import__("logging").getLogger("test"),
        ease=EasePipeline(),
        web=web,
        voice=VoiceInput(web),
        answers=AnswerEvents(web),
        config=_Config(),
        # Read only by a Level-2 Python rule (none here) and a spoken item (none here).
        paths=types.SimpleNamespace(user_files_dir=Path("user_files")),
        providers=None,
    )


@pytest.fixture
def col(monkeypatch) -> FakeCollection:
    collection = FakeCollection()
    window = types.SimpleNamespace(
        col=collection, reviewer=types.SimpleNamespace(card=None)
    )
    collection.window = window  # tests put a card in the reviewer through this
    monkeypatch.setattr("time.time", lambda: NOW)
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    monkeypatch.setattr(
        anki_compat, "note_type_typed_template_names", lambda _name: ["Typed"]
    )
    monkeypatch.setattr(
        anki_compat, "note_type_template_names", lambda _name: ["Typed", "Synonym"]
    )
    return collection


@pytest.fixture
def ops(monkeypatch) -> list:
    calls: list = []
    monkeypatch.setattr(
        anki_compat,
        "run_collection_op",
        lambda op, **kw: calls.append((op, kw)),
    )
    monkeypatch.setattr(anki_compat, "single_shot", lambda _ms, cb: calls.append(cb))
    return calls


@pytest.fixture
def plugin(gui_hooks, col, ops):
    instance = MemoryStagePlugin()
    ctx = _ctx()
    instance.on_enable(ctx)
    yield instance
    if instance._ctx is not None:
        instance.on_disable(ctx)


class TestTemplatesAreToldNothing:
    """Templates read core's ``window.omniaCard``, never Memory Stages' state (ADR-091)."""

    def test_no_review_side_gets_a_memory_stages_global(self, plugin, col, gui_hooks):
        card = col.add(1, 1, "Typed", ctype=2, reps=5, lapses=1)

        for kind in ("reviewQuestion", "reviewAnswer"):
            html = gui_hooks.card_will_show.fire("<p>front</p>", card, kind)
            assert "omniaMastery" not in (html or "")


class TestItGradesNothing:
    """ADR-094: no grader, no rule, no describer; its old score op is gone."""

    def test_nothing_is_registered_on_the_pipeline(self, plugin):
        assert not plugin._ctx.ease.has_transformers()
        assert plugin._ctx.ease.grader_order() == ()

    def test_the_old_score_op_is_not_routed(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=2)
        col.window.reviewer.card = card

        handled, _ = plugin._ctx.web._router.dispatch(
            "omnia:memory_stage:score:0:1:0", col.window.reviewer
        )

        assert handled is False
        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_it_knows_whether_typed_answers_are_graded_by_what_graders_measure(
        self, plugin
    ):
        from omnia.core.reviewer.ease_pipeline import GradeSource

        assert plugin._answers_graded() is False
        plugin._ctx.ease.add_transformer(
            "some_grader",
            lambda c, e, **_: None,
            measures=frozenset({GradeSource.TYPED}),
        )
        assert plugin._answers_graded() is True

    def test_switched_off_it_warns_of_nothing(self):
        assert MemoryStagePlugin()._answers_graded() is True


class TestFailureIsolation:
    def test_an_answer_failure_is_logged_not_raised(
        self, plugin, col, monkeypatch, caplog
    ):
        def boom(_card):
            raise RuntimeError("broken")

        monkeypatch.setattr(anki_compat, "card_note_type_name", boom)
        card = col.add(1, 1, "Typed", ctype=2)

        plugin._on_answer("reviewer", card, 3)

        assert "could not process an answer" in caplog.text


class TestAnswer:
    def test_a_lapse_expires_at_the_day_rollover(self, plugin, col, gui_hooks):
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=30, stability=30.0, days_since_review=1
        )
        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 1)

        gui_hooks.day_did_change.fire()

        assert plugin._lapsed == set()

    def test_a_lapse_is_made_good_by_a_good_answer_from_review(
        self, plugin, col, gui_hooks
    ):
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=30, stability=30.0, days_since_review=1
        )
        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 1)
        card.type = 3  # relearning: a Good here only finishes the relearning step
        gui_hooks.reviewer_did_show_question.fire(card)
        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)
        assert plugin._lapsed == {1}

        card.type = 2  # back in review, recalled
        gui_hooks.reviewer_did_show_question.fire(card)
        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        assert plugin._lapsed == set()

    def test_the_answers_undo_step_is_captured_at_answer_time(
        self, plugin, col, gui_hooks, ops
    ):
        card = col.add(1, 7, "Typed", ctype=2, ivl=3, stability=3.0)
        col.add(2, 7, "Synonym")  # fresh, word weak: the sweep will lock it
        col.answered(42)
        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)
        ((op, _kwargs),) = ops[-1:]

        op(col)

        assert ("merge", 42) in col.calls
        assert "undo_entry" not in col.names()

    def test_a_step_no_longer_on_top_is_not_joined(self, plugin, col, gui_hooks, ops):
        card = col.add(1, 7, "Typed", ctype=2, ivl=3, stability=3.0)
        col.add(2, 7, "Synonym")
        col.answered(42)
        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)
        col.answered(43)  # something else lands before the sweep runs
        ((op, _kwargs),) = ops[-1:]

        op(col)

        assert col.calls[0][0] == "undo_entry"  # not folded into step 43

    def test_a_lapse_is_remembered_for_the_session(self, plugin, col, gui_hooks):
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=30, stability=30.0, days_since_review=1
        )

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 1)

        assert plugin._lapsed == {1}

    def test_answering_a_prerequisite_sweeps_its_note_and_writes_no_stage(
        self, plugin, col, gui_hooks, ops
    ):
        card = col.add(
            1, 7, "Typed", ctype=2, ivl=30, stability=30.0, days_since_review=30
        )
        ops.clear()

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        ((op, kwargs),) = ops
        assert kwargs["initiator"] == "reviewer"
        col.answered()
        op(col)
        assert card.custom() == {}

    def test_a_card_nothing_waits_for_is_not_swept(self, plugin, col, gui_hooks, ops):
        card = col.add(1, 7, "Synonym", ctype=2, ivl=30, stability=30.0)
        ops.clear()

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        assert ops == []

    def test_a_note_type_not_set_up_is_never_written(self, plugin, col, gui_hooks, ops):
        card = col.add(1, 1, "Card 1", note_type="Basic", ctype=2, ivl=5, stability=5.0)
        ops.clear()

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        assert ops == []


class TestANoteTypeSwitchedOff:
    """Listed but switched off (its row's On/Off): its setup is kept, Memory Stages does not
    run on its cards: no form, no unlocking."""

    #: Vocab asking its Typed cards for "Word", and its Synonym cards opening after them.
    ASKING = {
        "enabled": True,
        "templates": {
            "Typed": {"answer_field": "Word"},
            "Synonym": {"unlocks_after": "Typed"},
        },
    }

    @staticmethod
    def _enabled(running: bool):
        instance = MemoryStagePlugin()
        entry = {**TestANoteTypeSwitchedOff.ASKING}
        if not running:
            entry["running"] = False
        ctx = _ctx(note_types={"Vocab": entry})
        instance.on_enable(ctx)
        return instance, ctx

    @pytest.fixture
    def off_plugin(self, gui_hooks, col, ops):
        instance, ctx = self._enabled(running=False)
        yield instance
        instance.on_disable(ctx)

    def test_its_cards_get_no_form(self, gui_hooks, col, ops, monkeypatch):
        monkeypatch.setattr(
            anki_compat, "card_note_fields", lambda _card: {"Word": "resilient"}
        )
        card = col.add(1, 1, "Typed", ctype=2, ivl=30, stability=30.0)
        for running, asked in ((True, True), (False, False)):
            instance, ctx = self._enabled(running)

            assert (instance._plan_for(card) is not None) is asked
            instance.on_disable(ctx)

    def test_answering_a_prerequisite_sweeps_nothing(
        self, off_plugin, col, gui_hooks, ops
    ):
        card = col.add(
            1, 7, "Typed", ctype=2, ivl=30, stability=30.0, days_since_review=30
        )
        ops.clear()

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        assert ops == []

    def test_switched_on_again_it_runs(self, plugin, col, gui_hooks, ops):
        # The fixture's plugin runs on the same entry with no switch stored.
        card = col.add(
            1, 7, "Typed", ctype=2, ivl=30, stability=30.0, days_since_review=30
        )
        ops.clear()

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        assert len(ops) == 1


class TestLifecycle:
    def test_enable_schedules_one_full_sweep(self, gui_hooks, col, ops):
        instance = MemoryStagePlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        first = ops.pop()  # the single_shot callback

        first()

        ((_op, kwargs),) = ops
        assert kwargs["initiator"] is None
        instance.on_disable(ctx)

    def test_a_sync_replaces_the_pending_startup_sweep(self, gui_hooks, col, ops):
        instance = MemoryStagePlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        startup = ops.pop()
        gui_hooks.sync_did_finish.fire()
        assert len(ops) == 1  # the sync's full sweep

        startup()

        assert len(ops) == 1  # no second one
        instance.on_disable(ctx)

    def test_a_timer_from_before_a_reload_does_nothing(self, gui_hooks, col, ops):
        instance = MemoryStagePlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        stale = ops.pop()
        instance.on_disable(ctx)
        instance.on_enable(ctx)
        ops.clear()

        stale()

        assert ops == []
        instance.on_disable(ctx)

    def test_disable_removes_every_hook_and_seam(self, gui_hooks, col, ops):
        instance = MemoryStagePlugin()
        ctx = _ctx()
        instance.on_enable(ctx)

        instance.on_disable(ctx)

        for hook in ("card_will_show", "reviewer_did_answer_card", "sync_did_finish"):
            assert getattr(gui_hooks, hook).count() == 0, hook
        assert not ctx.ease.has_transformers()
        assert ctx.web._router.dispatch("omnia:memory_stage:score:1:1:0", None) == (
            False,
            None,
        )

    def test_its_lock_mark_is_a_card_hold_while_it_runs(self, gui_hooks, col, ops):
        from omnia.core.components.services import CardHolds

        instance = MemoryStagePlugin()
        ctx = _ctx()
        instance.on_enable(ctx)

        assert [m.owner for m in CardHolds.now().marks] == ["memory_stage"]
        assert CardHolds.now().holders({MARK_KEY: "locked"}) == {"memory_stage"}

        instance.on_disable(ctx)

        assert CardHolds.now().marks == ()

    def test_switching_off_releases_the_locked_cards(self, gui_hooks, col, ops):
        instance = MemoryStagePlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        ops.clear()
        ctx.config.enabled = False  # the user's toggle persisted before on_disable

        instance.on_disable(ctx)

        ((op, _kwargs),) = ops
        assert op.__name__ == "clear_all"

    def test_a_profile_close_leaves_the_locks(self, gui_hooks, col, ops):
        instance = MemoryStagePlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        ops.clear()

        instance.on_disable(ctx)  # flag still on: profile close or a settings reload

        assert ops == []

    def test_a_sweep_that_released_notes_saves_the_daily_count_per_note_type(
        self, plugin, col
    ):
        plugin._ctx.config.section["unlock_counter"] = {
            "day": 1,
            "count": 9,
        }  # the old shape
        sweeper = types.SimpleNamespace(
            budgets={
                "Vocab": types.SimpleNamespace(
                    stored=lambda: {"day": TODAY, "count": 3}
                )
            },
            plan=types.SimpleNamespace(released_notes=3, released_by_type={"Vocab": 3}),
            caught_up=False,
        )

        plugin._sweeps.on_swept(sweeper)

        assert plugin._ctx.config.writes == [
            ("memory_stage", {"unlock_counter": {"Vocab": {"day": TODAY, "count": 3}}})
        ]
        assert plugin._sweeps.budget("Vocab").remaining(TODAY) == 7
        assert plugin._sweeps.budget("Other").remaining(TODAY) == 0  # not set up


def _secure_word_released_earlier(col: FakeCollection, nid: int) -> object:
    """A secure word whose Synonym card was released earlier but sits at the queue's end."""
    col.add(
        nid * 10,
        nid,
        "Typed",
        ctype=2,
        ivl=40,
        due=TODAY + 30,
        stability=40.0,
        days_since_review=1,
    )
    return col.add(
        nid * 10 + 1, nid, "Synonym", due=4200, custom={MARK_KEY: "unlocked"}
    )


class TestReleaseToFront:
    def test_the_first_full_sweep_catches_up_once(self, plugin, col):
        earlier = _secure_word_released_earlier(col, 1)
        sweeper = plugin._sweeps.make_sweeper()

        sweeper.run(col)
        plugin._sweeps.on_swept(sweeper)

        assert earlier.due == 0
        assert plugin._ctx.config.writes == [
            ("memory_stage", {"front_catch_up": {"done": True}})
        ]
        later = _secure_word_released_earlier(col, 2)
        col.calls.clear()
        again = plugin._sweeps.make_sweeper()
        again.run(col)
        assert later.due == 4200  # the catch-up is once per collection
        assert again.caught_up is False and col.calls == []

    def test_off_neither_catches_up_nor_moves_releases(self, gui_hooks, col, ops):
        instance = MemoryStagePlugin()
        ctx = _ctx(release_to_front=False)
        instance.on_enable(ctx)
        earlier = _secure_word_released_earlier(col, 1)
        locked = col.add(
            12, 1, "Synonym", queue=-1, due=4201, custom={MARK_KEY: "locked"}
        )
        sweeper = instance._sweeps.make_sweeper()

        sweeper.run(col)
        instance._sweeps.on_swept(sweeper)

        assert locked.queue == 0  # still released…
        assert (earlier.due, locked.due) == (4200, 4201)  # …but nothing moved
        assert "to_front" not in col.names()
        assert all("front_catch_up" not in values for _id, values in ctx.config.writes)
        instance.on_disable(ctx)


class TestNames:
    def test_the_display_name_changed_but_the_persisted_id_did_not(self):
        # The id is the config section, the pycmd prefix and the enable-map key (ADR-010/026):
        # renaming it would orphan every stored setting and break every template.
        assert MemoryStagePlugin.name == "Memory Stages"
        assert MemoryStagePlugin.id == "memory_stage"
