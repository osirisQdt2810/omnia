"""The plugin glue: template payload, score seam, answer handling, enable/disable."""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.components import services
from omnia.core.reviewer.ease_pipeline import EasePipeline, MeasuredEase
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery import WordMasteryPlugin
from omnia.plugins.reviewing.word_mastery.bridges.template import mastery_js
from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings
from omnia.plugins.reviewing.word_mastery.relations.sweeper import MARK_KEY, STAGE_KEY
from tests.plugins.reviewing.word_mastery.mastery_fakes import (
    NOW,
    TODAY,
    FakeCollection,
)

_NOTE_TYPES = {
    "Vocab": {
        "enabled": True,
        "relation_templates": ["Synonym"],
        "truth_templates": ["Typed"],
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
        settings=WordMasterySettings.parse_obj({"note_types": _NOTE_TYPES, **settings}),
        log=__import__("logging").getLogger("test"),
        ease=EasePipeline(),
        web=web,
        voice=VoiceInput(web),
        config=_Config(),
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
    instance = WordMasteryPlugin()
    ctx = _ctx()
    instance.on_enable(ctx)
    yield instance
    if instance._ctx is not None:
        instance.on_disable(ctx)


def _payload(html: str) -> dict:
    assert html.startswith("<script>window.omniaMastery = ")
    first = html[len("<script>window.omniaMastery = ") :]
    return json.loads(first[: first.index("; document")])


class TestTemplatePayload:
    def test_both_sides_get_the_global_and_the_event(self, plugin, col, gui_hooks):
        card = col.add(
            1,
            1,
            "Typed",
            ctype=2,
            ivl=30,
            stability=30.0,
            days_since_review=30,
            reps=5,
            lapses=1,
        )

        for kind in ("reviewQuestion", "reviewAnswer"):
            html = gui_hooks.card_will_show.fire("<p>front</p>", card, kind)
            assert html.endswith("<p>front</p>")
            assert 'new CustomEvent("omnia:mastery"' in html
            payload = _payload(html)
            assert payload["card_id"] == 1
            assert payload["stage"] == "transfer"
            assert payload["format"] == "produce"
            assert payload["truth_stage"] == "transfer"
            assert payload["auto_flip_active"] is False
            assert (payload["reps"], payload["lapses"]) == (5, 1)

    def test_other_render_kinds_are_left_alone(self, plugin, col, gui_hooks):
        card = col.add(1, 1, "Typed", ctype=2, ivl=30, stability=30.0)
        assert gui_hooks.card_will_show.fire("x", card, "clayoutQuestion") == "x"

    def test_the_word_is_read_from_its_truth_card(self, plugin, col, gui_hooks):
        # The auto-flipped card looks strong; the typed card says the word is new to memory.
        shown = col.add(
            1, 1, "Flip", ctype=2, ivl=60, stability=60.0, days_since_review=1
        )
        col.add(2, 1, "Typed", ctype=2, ivl=3, stability=3.0, days_since_review=1)

        payload = _payload(gui_hooks.card_will_show.fire("", shown, "reviewQuestion"))

        assert payload["stage"] == "transfer"
        assert payload["word_stage"] == "meaning"
        assert payload["truth_stage"] == "meaning"

    def test_a_note_type_not_set_up_is_still_told_its_own_stage(
        self, plugin, col, gui_hooks
    ):
        card = col.add(
            1,
            1,
            "Card 1",
            note_type="Basic",
            ctype=2,
            ivl=10,
            stability=10.0,
            days_since_review=1,
        )

        payload = _payload(gui_hooks.card_will_show.fire("", card, "reviewQuestion"))

        assert payload["stage"] == "usage"
        assert payload["word_stage"] == "usage"

    def test_auto_flip_is_asked_by_name(self, plugin, col, gui_hooks):
        services.provide(
            "auto_flip.runtime", types.SimpleNamespace(grades=lambda c: True)
        )
        card = col.add(1, 1, "Typed", ctype=0)

        payload = _payload(gui_hooks.card_will_show.fire("", card, "reviewQuestion"))

        assert payload["auto_flip_active"] is True
        assert payload["format"] == "choice"

    def test_a_format_the_templates_cannot_show_is_mapped_to_one_they_can(
        self, gui_hooks, col, ops
    ):
        # A new card wants "choice"; this note type's cards have no options list.
        note_types = {"Vocab": {**_NOTE_TYPES["Vocab"], "formats": ["cued", "produce"]}}
        instance = WordMasteryPlugin()
        ctx = _ctx(note_types=note_types)
        instance.on_enable(ctx)
        card = col.add(1, 1, "Typed", ctype=0)

        payload = _payload(gui_hooks.card_will_show.fire("", card, "reviewQuestion"))
        instance.on_disable(ctx)

        assert payload["format"] == "cued"
        assert payload["format_wanted"] == "choice"

    def test_with_every_format_supported_both_keys_agree(self, plugin, col, gui_hooks):
        card = col.add(1, 1, "Typed", ctype=0)

        payload = _payload(gui_hooks.card_will_show.fire("", card, "reviewQuestion"))

        assert payload["format"] == payload["format_wanted"] == "choice"

    def test_off_when_not_exposed(self, gui_hooks, col, ops):
        instance = WordMasteryPlugin()
        instance.on_enable(_ctx(expose_to_templates=False))
        card = col.add(1, 1, "Typed", ctype=2, ivl=5, stability=5.0)

        assert gui_hooks.card_will_show.fire("x", card, "reviewQuestion") == "x"

    def test_mastery_js_shape(self):
        js = mastery_js({"stage": "usage"})
        assert js == (
            'window.omniaMastery = {"stage": "usage"}; '
            'document.dispatchEvent(new CustomEvent("omnia:mastery", '
            '{detail: {"stage": "usage"}}));'
        )


class TestTemplateScore:
    def _staged(self, plugin, col, monkeypatch, message: str, context="reviewer"):
        card = col.add(1, 1, "Typed", ctype=2, ivl=5, stability=5.0)
        reviewer = col.window.reviewer
        reviewer.card = card
        sender = reviewer if context == "reviewer" else context
        handled, result = plugin._ctx.web._router.dispatch(message, sender)
        assert handled
        return card, result

    def test_a_score_from_card_layout_or_the_previewer_is_refused(
        self, plugin, col, monkeypatch
    ):
        # Same template, same pycmd — but the sender is not the reviewer, so the score must
        # not grade the card the reviewer has open.
        previewer = types.SimpleNamespace(card="preview")
        card, result = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:0:1:0", previewer
        )

        assert result["ok"] is False
        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_a_score_with_no_card_in_the_reviewer_is_refused(self, plugin, col):
        reviewer = col.window.reviewer
        handled, result = plugin._ctx.web._router.dispatch(
            "omnia:word_mastery:score:1:1:0", reviewer
        )
        assert handled and result["ok"] is False

    def test_a_score_naming_this_card_is_taken(self, plugin, col, monkeypatch):
        card, result = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:0:1:0:1"
        )
        assert result["ok"] is True
        assert plugin._ctx.ease.compute_ease(card, 3) == 1

    def test_a_score_naming_another_card_is_refused(self, plugin, col, monkeypatch):
        card, result = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:0:1:0:999"
        )
        assert result == {"ok": False, "error": "score is for another card"}
        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_a_reported_score_grades_the_card(self, plugin, col, monkeypatch):
        card, result = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:2:4:3000"
        )

        assert result == {"ok": True, "ease": 2}
        ease = plugin._ctx.ease.compute_ease(card, 3)  # auto-flip's Good
        assert ease == 2

    def test_the_grade_is_a_measurement(self, plugin, col, monkeypatch):
        card, _ = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:0:3:900"
        )
        assert isinstance(plugin._transform(card, 3), MeasuredEase)

    @pytest.mark.parametrize(
        ("message", "score"),
        [
            ("omnia:word_mastery:score:2:4:3000", 0.5),
            ("omnia:word_mastery:score:1:1:900", 1.0),
            ("omnia:word_mastery:score:0:3:900", 0.0),
        ],
    )
    def test_the_measurement_carries_the_share_right(
        self, plugin, col, monkeypatch, message, score
    ):
        card, _ = self._staged(plugin, col, monkeypatch, message)
        assert plugin._transform(card, 3, apply=False).score == score

    def test_a_later_rule_sees_the_measured_grade_and_its_score(
        self, plugin, col, monkeypatch
    ):
        card, _ = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:4:4:900"
        )
        seen: list = []
        plugin._ctx.ease.add_transformer(
            "overdue_guard", lambda c, e: seen.append(e), priority=200
        )

        assert plugin._ctx.ease.compute_ease(card, 3) == 3
        assert isinstance(seen[0], MeasuredEase) and seen[0].score == 1.0

    def test_no_score_leaves_the_ease_alone(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=2)
        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_a_preview_peeks_and_the_answer_consumes(self, plugin, col, monkeypatch):
        card, _ = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:0:1:0"
        )

        assert plugin._ctx.ease.compute_ease(card, 3, apply=False) == 1
        assert plugin._ctx.ease.compute_ease(card, 3) == 1
        assert plugin._ctx.ease.compute_ease(card, 3) == 3  # used up

    def test_a_new_card_clears_a_staged_score(
        self, plugin, col, monkeypatch, gui_hooks
    ):
        card, _ = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:0:1:0"
        )

        gui_hooks.reviewer_did_show_question.fire(card)

        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_an_invalid_score_is_refused(self, plugin, col, monkeypatch):
        card, result = self._staged(
            plugin, col, monkeypatch, "omnia:word_mastery:score:5:4:0"
        )

        assert result["ok"] is False
        assert plugin._ctx.ease.compute_ease(card, 3) == 3


class TestFailureIsolation:
    def test_a_payload_failure_renders_the_card_unchanged(
        self, plugin, col, monkeypatch
    ):
        def boom(_card):
            raise RuntimeError("broken")

        monkeypatch.setattr(plugin, "_report", boom)
        card = col.add(1, 1, "Typed", ctype=2)

        assert (
            plugin._on_card_will_show("<p>x</p>", card, "reviewQuestion") == "<p>x</p>"
        )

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
        payload = _payload(gui_hooks.card_will_show.fire("", card, "reviewQuestion"))

        assert payload["stage"] == "meaning"

    def test_answering_a_core_card_sweeps_its_note_and_records_the_stage(
        self, plugin, col, gui_hooks, ops
    ):
        card = col.add(
            1, 7, "Typed", ctype=2, ivl=30, stability=30.0, days_since_review=30
        )
        gui_hooks.card_will_show.fire("", card, "reviewQuestion")
        ops.clear()

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        ((op, kwargs),) = ops
        assert kwargs["initiator"] == "reviewer"
        col.answered()
        op(col)
        assert card.custom() == {STAGE_KEY: 2}

    def test_an_unchanged_stage_is_not_written_again(self, plugin, col, gui_hooks, ops):
        card = col.add(
            1,
            7,
            "Typed",
            note_type="Plain",
            ctype=2,
            ivl=30,
            stability=30.0,
            days_since_review=30,
            custom={STAGE_KEY: 2},
        )
        plugin._roles["Plain"] = plugin._roles["Vocab"].__class__()  # no relations
        gui_hooks.card_will_show.fire("", card, "reviewQuestion")
        ops.clear()

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        assert ops == []

    def test_a_note_type_not_set_up_is_never_written(self, plugin, col, gui_hooks, ops):
        card = col.add(1, 1, "Card 1", note_type="Basic", ctype=2, ivl=5, stability=5.0)
        gui_hooks.card_will_show.fire("", card, "reviewQuestion")
        ops.clear()

        gui_hooks.reviewer_did_answer_card.fire("reviewer", card, 3)

        assert ops == []


class TestLifecycle:
    def test_enable_schedules_one_full_sweep(self, gui_hooks, col, ops):
        instance = WordMasteryPlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        first = ops.pop()  # the single_shot callback

        first()

        ((_op, kwargs),) = ops
        assert kwargs["initiator"] is None
        instance.on_disable(ctx)

    def test_a_sync_replaces_the_pending_startup_sweep(self, gui_hooks, col, ops):
        instance = WordMasteryPlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        startup = ops.pop()
        gui_hooks.sync_did_finish.fire()
        assert len(ops) == 1  # the sync's full sweep

        startup()

        assert len(ops) == 1  # no second one
        instance.on_disable(ctx)

    def test_a_timer_from_before_a_reload_does_nothing(self, gui_hooks, col, ops):
        instance = WordMasteryPlugin()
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
        instance = WordMasteryPlugin()
        ctx = _ctx()
        instance.on_enable(ctx)

        instance.on_disable(ctx)

        for hook in ("card_will_show", "reviewer_did_answer_card", "sync_did_finish"):
            assert getattr(gui_hooks, hook).count() == 0, hook
        assert not ctx.ease.has_transformers()
        assert ctx.web._router.dispatch("omnia:word_mastery:score:1:1:0", None) == (
            False,
            None,
        )

    def test_switching_off_releases_the_locked_cards(self, gui_hooks, col, ops):
        instance = WordMasteryPlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        ops.clear()
        ctx.config.enabled = False  # the user's toggle persisted before on_disable

        instance.on_disable(ctx)

        ((op, _kwargs),) = ops
        assert op.__name__ == "clear_all"

    def test_a_profile_close_leaves_the_locks(self, gui_hooks, col, ops):
        instance = WordMasteryPlugin()
        ctx = _ctx()
        instance.on_enable(ctx)
        ops.clear()

        instance.on_disable(ctx)  # flag still on: profile close or a settings reload

        assert ops == []

    def test_a_sweep_that_released_words_saves_the_daily_count(self, plugin, col):
        sweeper = types.SimpleNamespace(
            budget=types.SimpleNamespace(stored=lambda: {"day": TODAY, "count": 3}),
            plan=types.SimpleNamespace(released_notes=3),
            caught_up=False,
        )

        plugin._sweeps.on_swept(sweeper)

        assert plugin._ctx.config.writes == [
            ("word_mastery", {"unlock_counter": {"day": TODAY, "count": 3}})
        ]
        assert plugin._sweeps.budget().remaining(TODAY) == 7


class TestQuizDescriber:
    """Word Mastery tells the grading-status label about the quiz on the card."""

    def _reporting(self, monkeypatch, reports: bool) -> None:
        source = 'pycmd("omnia:word_mastery:score:1:1")' if reports else "{{Front}}"
        monkeypatch.setattr(
            anki_compat, "card_template_sources", lambda c: (source, "")
        )

    def test_a_reporting_template_is_waiting_for_the_quiz(
        self, plugin, col, monkeypatch
    ):
        self._reporting(monkeypatch, True)
        card = col.add(1, 1, "Typed", ctype=2)
        [status] = plugin._ctx.ease.describe_all(card)
        assert status.state == "waiting for a quiz answer"

    def test_other_cards_are_not_listed(self, plugin, col, monkeypatch):
        self._reporting(monkeypatch, False)
        card = col.add(1, 1, "Typed", ctype=2)
        assert plugin._ctx.ease.describe_all(card) == []

    def test_a_reported_score_is_described_and_announced(
        self, plugin, col, monkeypatch
    ):
        self._reporting(monkeypatch, True)
        heard: list = []
        plugin._ctx.ease.add_status_listener("probe", lambda: heard.append(True))
        card = col.add(1, 1, "Typed", ctype=2)
        col.window.reviewer.card = card

        plugin._ctx.web._router.dispatch(
            "omnia:word_mastery:score:0:2:900", col.window.reviewer
        )

        [status] = plugin._ctx.ease.describe_all(card)
        assert status.state == "measured: Again"
        assert heard == [True]

    def _score(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=2)
        col.window.reviewer.card = card
        plugin._ctx.web._router.dispatch(
            "omnia:word_mastery:score:0:2:900", col.window.reviewer
        )
        return card

    def test_the_slow_limit_in_the_reason_is_the_setting(
        self, plugin, col, monkeypatch
    ):
        self._reporting(monkeypatch, True)
        card = col.add(1, 1, "Typed", ctype=2)
        col.window.reviewer.card = card
        plugin._ctx.web._router.dispatch(
            "omnia:word_mastery:score:4:4:61000", col.window.reviewer
        )

        [status] = plugin._ctx.ease.describe_all(card)
        assert status.state == "measured: Hard"
        assert (
            "slower than 60 s" in status.reason
        )  # the 60 s default, read off settings

    def test_a_new_question_clears_a_staged_score_and_says_so(
        self, plugin, col, monkeypatch, gui_hooks
    ):
        self._reporting(monkeypatch, True)
        card = self._score(plugin, col)
        heard: list = []
        plugin._ctx.ease.add_status_listener("probe", lambda: heard.append(True))

        gui_hooks.reviewer_did_show_question.fire(card)

        assert plugin._ctx.ease.describe_all(card)[0].state == (
            "waiting for a quiz answer"
        )
        assert heard == [True]

    def test_the_answer_side_shows_the_grade_the_question_side_measured(
        self, plugin, col, monkeypatch
    ):
        self._reporting(monkeypatch, True)
        card = self._score(plugin, col)

        col.window.reviewer.state = "answer"

        [status] = plugin._ctx.ease.describe_all(card)
        assert status.state == "measured: Again"
        assert plugin._ctx.ease.decide(card, 3, apply=False).final == 1

    def test_the_answer_side_does_not_wait_for_a_quiz_that_sent_nothing(
        self, plugin, col, monkeypatch
    ):
        # A hint round, or a quiz left unfinished: flipped with no report, none is coming.
        self._reporting(monkeypatch, True)
        card = col.add(1, 1, "Typed", ctype=2)
        col.window.reviewer.card = card

        col.window.reviewer.state = "answer"

        [status] = plugin._ctx.ease.describe_all(card)
        assert (status.state, status.applies) == ("no quiz score", False)
        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_nothing_asked_is_described_and_leaves_the_press_alone(
        self, plugin, col, monkeypatch
    ):
        self._reporting(monkeypatch, True)
        heard: list = []
        plugin._ctx.ease.add_status_listener("probe", lambda: heard.append(True))
        card = col.add(1, 1, "Typed", ctype=2)
        col.window.reviewer.card = card

        reply = plugin._ctx.web._router.dispatch(
            f"omnia:word_mastery:score:0:0:0:{card.id}", col.window.reviewer
        )

        assert reply == (True, {"ok": True, "ease": None})
        [status] = plugin._ctx.ease.describe_all(card)
        assert (status.state, status.applies) == ("nothing to score", False)
        assert heard == [True]
        assert plugin._ctx.ease.compute_ease(card, 4) == 4

    def test_leaving_the_reviewer_drops_a_staged_score(
        self, plugin, col, monkeypatch, gui_hooks
    ):
        self._reporting(monkeypatch, True)
        card = self._score(plugin, col)

        gui_hooks.reviewer_will_end.fire()

        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_disable_removes_the_describer(self, plugin, col, monkeypatch):
        self._reporting(monkeypatch, True)
        ctx = plugin._ctx
        plugin.on_disable(ctx)
        assert ctx.ease.describe_all(col.add(1, 1, "Typed", ctype=2)) == []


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
            ("word_mastery", {"front_catch_up": {"done": True}})
        ]
        later = _secure_word_released_earlier(col, 2)
        col.calls.clear()
        again = plugin._sweeps.make_sweeper()
        again.run(col)
        assert later.due == 4200  # the catch-up is once per collection
        assert again.caught_up is False and col.calls == []

    def test_off_neither_catches_up_nor_moves_releases(self, gui_hooks, col, ops):
        instance = WordMasteryPlugin()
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
        assert WordMasteryPlugin.name == "Memory Stages"
        assert WordMasteryPlugin.id == "word_mastery"
