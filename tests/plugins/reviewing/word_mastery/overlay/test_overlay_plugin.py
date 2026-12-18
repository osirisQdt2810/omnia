"""The answer panel's glue: what the web injector draws, a pick published, the help declared."""

from __future__ import annotations

import json
import types
from pathlib import Path

import pytest

from omnia.core.reviewer.answer_events import CHOICE, AnswerEvent, AnswerEvents
from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery import WordMasteryPlugin
from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings
from omnia.plugins.reviewing.word_mastery.overlay.answer import CLEAR_JS
from tests.plugins.reviewing.word_mastery.mastery_fakes import NOW, FakeCollection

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
        settings=WordMasterySettings.parse_obj(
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
    instance = WordMasteryPlugin()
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
        plugin = WordMasteryPlugin()
        plugin.on_enable(_ctx(_ENTRY, choice_spoken_penalty=0.2))
        try:
            card = col.add(1, 1, "Typed", ctype=0)
            _show(plugin, col, card)

            gui_hooks.reviewer_did_show_question.fire(card)

            assert plugin._ctx.ease.penalty(card) == 0.2
        finally:
            plugin.on_disable(plugin._ctx)

    def test_at_its_default_a_choice_declares_none(self, plugin, col, gui_hooks):
        card = col.add(1, 1, "Typed", ctype=0)
        _show(plugin, col, card)

        gui_hooks.reviewer_did_show_question.fire(card)

        assert plugin._ctx.ease.penalty(card) == 0.0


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

        assert plugin._ctx.ease.penalty(card) == pytest.approx(0.03)
        assert heard == [True]  # the label redraws with it
        assert plugin._ctx.ease.describe_all(card) == []  # it describes nothing

    def test_the_type_form_draws_nothing_in_type_mode(self, plugin, col):
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=20, stability=20.0, days_since_review=1
        )
        assert _show(plugin, col, card) is None
        assert plugin._overlay.draw(card) == CLEAR_JS
        plugin._ctx.ease.declare_penalty("word_mastery", card, 0.5)  # a stale one

        plugin._on_question(card)

        assert plugin._ctx.ease.penalty(card) == 0.0  # withdrawn

    def test_the_plan_is_kept_per_review(self, plugin, col):
        card = self._cue_card(col)
        first = plugin._plan_for(card)
        assert plugin._plan_for(card) is first
        card.reps += 1
        assert plugin._plan_for(card) is not first

    def test_a_self_asking_or_unconfigured_card_has_no_plan(self, plugin, col):
        assert plugin._plan_for(col.add(2, 2, "Synonym", ctype=0)) is None
        assert plugin._plan_for(col.add(3, 3, "Card 1", note_type="Basic")) is None


class TestLifecycle:
    def test_off_leaves_no_hook_penalty_or_handler(self, gui_hooks, col):
        hooks = anki_compat.anki_hooks()
        before = (
            hooks.card_did_render.count(),
            hooks.field_filter.count(),
            gui_hooks.card_will_show.count(),
        )
        plugin = WordMasteryPlugin()
        ctx = _ctx(_ENTRY)
        plugin.on_enable(ctx)
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=3, stability=3.0, days_since_review=1
        )
        _show(plugin, col, card)
        plugin._on_question(card)
        assert ctx.ease.penalty(card) > 0

        plugin.on_disable(ctx)

        after = (
            hooks.card_did_render.count(),
            hooks.field_filter.count(),
            gui_hooks.card_will_show.count(),
        )
        assert after == before
        assert ctx.ease.penalty(card) == 0.0 and not ctx.ease.has_transformers()
        assert ctx.web._router.dispatch("omnia:word_mastery:pick:0:1", None) == (
            False,
            None,
        )
