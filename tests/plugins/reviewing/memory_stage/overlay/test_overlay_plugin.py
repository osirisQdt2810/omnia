"""The answer panel's glue: what the web injector draws, a pick published, the help declared."""

from __future__ import annotations

import json
import types
from pathlib import Path

import pytest

from omnia.core.reviewer.answer_events import CHOICE, AnswerEvent, AnswerEvents
from omnia.core.reviewer.ease_pipeline import EasePipeline, GradeSource, HelpPenalty
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.memory_stage import MemoryStagePlugin
from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
from omnia.plugins.reviewing.memory_stage.overlay.answer import CLEAR_JS
from tests.plugins.reviewing.memory_stage.memory_stage_fakes import NOW, FakeCollection

_ENTRY = {
    "enabled": True,
    "cue_penalties": {"first_last": 0.03},
    "templates": {
        "Typed": {"answer_field": "Phrasal", "cue_style": "first_last"},
        "Synonym": {"unlocks_after": "Typed"},
    },
}
_ANSWERS = {1: "give up", 2: "give in", 3: "give out", 4: "give away", 5: "take up"}
_RENDER = "window.omniaOverlay && window.omniaOverlay.render("


TYPED, SPOKEN = GradeSource.TYPED, GradeSource.SPOKEN


def _score(ctx, card, source: GradeSource, measured: float = 1.0) -> float:
    """What a grader measuring ``source`` at ``measured`` grades ``card`` at (ADR-112)."""
    return ctx.ease.adjust(card, source, measured).final


class _Config:
    def __init__(self) -> None:
        self.section: dict = {}

    def is_enabled(self, _plugin_id: str) -> bool:
        return True

    def raw_section(self, _plugin_id: str) -> dict:
        return dict(self.section)

    def update_section(self, _plugin_id: str, values: dict) -> None:
        self.section.update(values)


def _ctx(entry: dict, **settings) -> types.SimpleNamespace:
    web = WebInjector()
    return types.SimpleNamespace(
        settings=MemoryStageSettings.parse_obj(
            {"note_types": {"Vocab": entry}, **settings}
        ),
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
        col=collection,
        reviewer=types.SimpleNamespace(card=None, web=None, state="question"),
    )
    collection.window = window
    collection.has_box = True
    monkeypatch.setattr("time.time", lambda: NOW)
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    monkeypatch.setattr(anki_compat, "note_type_typed_template_names", lambda _n: [])
    monkeypatch.setattr(
        anki_compat, "note_type_template_names", lambda _n: ["Typed", "Synonym"]
    )
    monkeypatch.setattr(
        anki_compat, "card_note_fields", lambda card: {"Phrasal": _ANSWERS[card.nid]}
    )
    monkeypatch.setattr(
        anki_compat,
        "note_type_field_values",
        lambda note_type, fields, **_kw: [
            (nid, {"Phrasal": text}) for nid, text in _ANSWERS.items()
        ],
    )
    monkeypatch.setattr(
        anki_compat,
        "card_template_sources",
        lambda _card: ("{{Meaning}}", "{{Phrasal}}"),
    )
    monkeypatch.setattr(
        anki_compat, "card_has_typing_box", lambda _c: collection.has_box
    )
    monkeypatch.setattr(anki_compat, "run_collection_op", lambda *a, **k: None)
    monkeypatch.setattr(anki_compat, "run_in_background", lambda *a, **k: None)
    monkeypatch.setattr(anki_compat, "single_shot", lambda *_a: None)
    return collection


@pytest.fixture
def plugin(gui_hooks, col):
    instance = MemoryStagePlugin()
    instance.on_enable(_ctx(_ENTRY))
    yield instance
    if instance._ctx is not None:
        instance.on_disable(instance._ctx)


def _show(plugin, col, card) -> dict | None:
    col.window.reviewer.card = card
    js = plugin._overlay.draw(card)
    if not js or not js.startswith(_RENDER):
        return None
    return json.loads(js[len(_RENDER) : -2])


def _pick(plugin, col, index, card_id=None, sender=None, elapsed=None):
    card = col.window.reviewer.card
    data = {"args": [str(index), str(card.id if card_id is None else card_id)]}
    if elapsed is not None:
        data["args"].append(str(elapsed))
    return plugin._overlay.on_pick(
        data, col.window.reviewer if sender is None else sender
    )


def _heard(plugin) -> list:
    """The answer events published from now on."""
    events: list = []
    plugin._ctx.answers.subscribe("probe", lambda _card, event: events.append(event))
    return events


class TestChoice:
    def test_a_new_card_shows_options_with_its_box_hidden(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        payload = _show(plugin, col, card)
        assert payload["panel"] == "choice" and payload["hide_type_box"] is True

    def test_no_voice_expectation_at_a_choice(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        _show(plugin, col, card)
        assert plugin._ctx.voice.expected(1) is None

    def test_a_right_pick_publishes_one_timed_choice_and_grades_nothing(
        self, plugin, col
    ):
        card = col.add(1, 1, "Typed", ctype=0)
        payload = _show(plugin, col, card)
        events = _heard(plugin)

        reply = _pick(plugin, col, payload["correct"], elapsed=1800)

        assert reply == {"ok": True, "correct": True}
        assert events == [AnswerEvent(1, CHOICE, 1, 1, 1800)]
        assert (
            plugin._ctx.ease.compute_ease(card, 4) == 4
        )  # Memory Stages grades nothing

    def test_a_wrong_pick_publishes_zero_of_one(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        payload = _show(plugin, col, card)
        events = _heard(plugin)

        _pick(plugin, col, (payload["correct"] + 1) % 4)

        assert events == [AnswerEvent(1, CHOICE, 0, 1, 0)]  # no time sent: 0

    def test_a_pick_is_checked_for_sender_card_and_panel(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        _show(plugin, col, card)
        assert _pick(plugin, col, 0, sender=object())["ok"] is False
        assert _pick(plugin, col, 0, card_id=99)["ok"] is False
        assert (
            plugin._overlay.on_pick({"args": ["x", "1"]}, col.window.reviewer)["ok"]
            is False
        )
        other = col.add(2, 2, "Synonym", ctype=0)
        col.window.reviewer.card = other
        assert _pick(plugin, col, 0)["ok"] is False  # no panel on this card
        assert plugin._ctx.answers.latest(card) is None

    def test_a_choice_declares_the_spoken_answer_penalty(self, gui_hooks, col):
        plugin = MemoryStagePlugin()
        plugin.on_enable(_ctx(_ENTRY, choice_spoken_penalty=0.2))
        try:
            card = col.add(1, 1, "Typed", ctype=0)
            _show(plugin, col, card)

            gui_hooks.reviewer_did_show_question.fire(card)

            # Only a spoken answer pays it: a click, or a typed box, never does.
            assert _score(plugin._ctx, card, SPOKEN) == 0.8
            assert _score(plugin._ctx, card, GradeSource.CHOICE) == 1.0
            assert _score(plugin._ctx, card, TYPED) == 1.0
        finally:
            plugin.on_disable(plugin._ctx)

    def test_at_its_default_a_choice_declares_none(self, plugin, col, gui_hooks):
        card = col.add(1, 1, "Typed", ctype=0)
        _show(plugin, col, card)

        gui_hooks.reviewer_did_show_question.fire(card)

        assert _score(plugin._ctx, card, SPOKEN) == 1.0


class TestCueAndType:
    def _cue_card(self, col):
        return col.add(
            1, 1, "Typed", ctype=2, ivl=3, stability=3.0, days_since_review=1
        )

    def test_a_cue_shows_the_hint_and_declares_its_penalty(
        self, plugin, col, gui_hooks
    ):
        card = self._cue_card(col)
        heard: list = []
        plugin._ctx.ease.add_status_listener("probe", lambda: heard.append(True))
        payload = _show(plugin, col, card)
        assert payload["panel"] == "hint" and payload["cue"] == "g _ _ e   u p"

        gui_hooks.reviewer_did_show_question.fire(card)

        assert _score(plugin._ctx, card, TYPED) == pytest.approx(0.97)
        assert _score(plugin._ctx, card, SPOKEN) == pytest.approx(0.97)
        assert _score(plugin._ctx, card, GradeSource.CHOICE) == 1.0
        assert heard == [True]  # the label redraws with it
        assert plugin._ctx.ease.describe_all(card) == []  # it describes nothing

    def test_the_type_form_draws_nothing_in_type_mode(self, plugin, col):
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=20, stability=20.0, days_since_review=1
        )
        assert _show(plugin, col, card) is None
        assert plugin._overlay.draw(card) == CLEAR_JS
        stale = HelpPenalty(0.5, {TYPED}, "hint")
        plugin._ctx.ease.declare("memory_stage", card, stale)

        plugin._on_question(card)

        assert _score(plugin._ctx, card, TYPED) == 1.0  # withdrawn

    def test_the_plan_is_kept_per_review(self, plugin, col):
        card = self._cue_card(col)
        first = plugin._plan_for(card)
        assert plugin._plan_for(card) is first
        card.reps += 1
        assert plugin._plan_for(card) is not first

    def test_a_self_asking_or_unconfigured_card_has_no_plan(self, plugin, col):
        assert plugin._plan_for(col.add(2, 2, "Synonym", ctype=0)) is None
        assert plugin._plan_for(col.add(3, 3, "Card 1", note_type="Basic")) is None


class TestTheLevelTwoReward:
    """A Level-2 round declares its reward on every answer (ADR-112)."""

    @staticmethod
    def _level_two(plugin, monkeypatch):
        from omnia.plugins.reviewing.memory_stage.asking.forms import AnswerForm
        from omnia.plugins.reviewing.memory_stage.asking.levels import Round
        from omnia.plugins.reviewing.memory_stage.asking.plan import ShowPlan
        from omnia.plugins.reviewing.memory_stage.asking.template_spec import (
            TemplateSpec,
        )
        from omnia.plugins.reviewing.memory_stage.quiz import AnswerText

        spec = TemplateSpec.of("Typed", {"answer_field": "Phrasal"})
        round_ = Round(2, AnswerForm.TYPE, "Synonyms", AnswerText("quit"))
        plan = ShowPlan(1, 0, spec, AnswerForm.TYPE, round=round_)
        monkeypatch.setattr(plugin, "_plan_for", lambda card: plan)

    def test_every_source_earns_it(self, plugin, col, monkeypatch):
        card = col.add(1, 1, "Typed", ctype=2, ivl=90, stability=90.0)
        self._level_two(plugin, monkeypatch)

        plugin._on_question(card)

        for source in (TYPED, GradeSource.CHOICE, SPOKEN):
            assert _score(plugin._ctx, card, source, 0.0) == 0.5
            assert _score(plugin._ctx, card, source, 0.95) == pytest.approx(0.975)

    def test_its_value_is_the_setting(self, gui_hooks, col, monkeypatch):
        plugin = MemoryStagePlugin()
        plugin.on_enable(_ctx(_ENTRY, level_two_reward=0.0))
        try:
            card = col.add(1, 1, "Typed", ctype=2, ivl=90, stability=90.0)
            self._level_two(plugin, monkeypatch)

            plugin._on_question(card)

            assert _score(plugin._ctx, card, TYPED, 0.0) == 0.0
        finally:
            plugin.on_disable(plugin._ctx)

    def test_level_one_earns_nothing(self, plugin, col):
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=20, stability=20.0, days_since_review=1
        )

        plugin._on_question(card)

        assert _score(plugin._ctx, card, TYPED, 0.0) == 0.0


class TestLifecycle:
    def test_off_leaves_no_hook_penalty_or_handler(self, gui_hooks, col):
        hooks = anki_compat.anki_hooks()
        before = (
            hooks.card_did_render.count(),
            hooks.field_filter.count(),
            gui_hooks.card_will_show.count(),
        )
        plugin = MemoryStagePlugin()
        ctx = _ctx(_ENTRY)
        plugin.on_enable(ctx)
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=3, stability=3.0, days_since_review=1
        )
        _show(plugin, col, card)
        plugin._on_question(card)
        assert _score(ctx, card, TYPED) < 1.0

        plugin.on_disable(ctx)

        after = (
            hooks.card_did_render.count(),
            hooks.field_filter.count(),
            gui_hooks.card_will_show.count(),
        )
        assert after == before
        assert _score(ctx, card, TYPED) == 1.0 and not ctx.ease.has_transformers()
        assert ctx.web._router.dispatch("omnia:memory_stage:pick:0:1", None) == (
            False,
            None,
        )


class TestACardAnotherFeatureAsks:
    """A card claimed through ``ctx.answers.askers`` gets no panel, but its form is offered."""

    def test_no_panel_and_no_plan_on_a_claimed_card(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        plugin._ctx.answers.askers.claim("step_through", lambda c: c.id == 1)

        assert _show(plugin, col, card) is None
        assert plugin._plan_for(card) is None

    def test_its_form_is_published_by_name_while_on(self, plugin, col):
        from omnia.core.components import services
        from omnia.plugins.reviewing.memory_stage.asking.forms import FORMS_CAPABILITY

        card = col.add(1, 1, "Typed", ctype=0)
        plugin._ctx.answers.askers.claim("step_through", lambda _c: True)
        decision = services.lookup(FORMS_CAPABILITY)

        assert decision.form_for(card) == "choice"
        plugin.on_disable(plugin._ctx)
        assert services.lookup(FORMS_CAPABILITY) is None

    def test_a_card_it_does_not_ask_has_no_form(self, plugin, col):
        from omnia.core.components import services
        from omnia.plugins.reviewing.memory_stage.asking.forms import FORMS_CAPABILITY

        other = col.add(2, 2, "Synonym", ctype=0)

        assert services.lookup(FORMS_CAPABILITY).form_for(other) == ""
