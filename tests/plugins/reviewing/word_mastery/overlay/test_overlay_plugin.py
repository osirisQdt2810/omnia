"""The answer panel's glue: what the web injector draws, a pick's grade, the lifecycle."""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.reviewer.ease_pipeline import EasePipeline, MeasuredEase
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


def _ctx(entry: dict) -> types.SimpleNamespace:
    web = WebInjector()
    return types.SimpleNamespace(
        settings=WordMasterySettings.parse_obj({"note_types": {"Vocab": entry}}),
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


def _pick(plugin, col, index, card_id=None, sender=None):
    card = col.window.reviewer.card
    data = {"args": [str(index), str(card.id if card_id is None else card_id)]}
    return plugin._overlay.on_pick(
        data, col.window.reviewer if sender is None else sender
    )


class TestChoice:
    def test_a_new_card_shows_options_with_its_box_hidden(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        payload = _show(plugin, col, card)
        assert payload["panel"] == "choice" and payload["hide_type_box"] is True

    def test_no_voice_expectation_at_a_choice(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        _show(plugin, col, card)
        assert plugin._ctx.voice.expected(1) is None

    def test_a_right_pick_grades_good_as_a_plain_int(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        payload = _show(plugin, col, card)

        reply = _pick(plugin, col, payload["correct"])

        assert reply["ok"] and reply["correct"] is True
        ease = plugin._ctx.ease.compute_ease(card, 4)
        assert ease == 3 and not isinstance(ease, MeasuredEase)

    def test_a_wrong_pick_grades_again(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        payload = _show(plugin, col, card)

        _pick(plugin, col, (payload["correct"] + 1) % 4)

        assert plugin._ctx.ease.compute_ease(card, 3) == 1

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
        assert plugin._picks == {}


class TestCueAndType:
    def _cue_card(self, col):
        return col.add(
            1, 1, "Typed", ctype=2, ivl=3, stability=3.0, days_since_review=1
        )

    def test_a_cue_shows_the_hint_and_its_penalty_weighs_a_measured_score(
        self, plugin, col
    ):
        card = self._cue_card(col)
        payload = _show(plugin, col, card)
        assert payload["panel"] == "hint" and payload["cue"] == "g _ _ e   u p"
        assert plugin._ctx.ease.adjust_score(card, 1.0) == pytest.approx(0.97)
        (status,) = plugin._ctx.ease.describe_all(card)
        assert status.state == "cue hint (first-last)"
        assert "3 %" in status.reason

    def test_the_type_form_draws_nothing_in_type_mode(self, plugin, col):
        card = col.add(
            1, 1, "Typed", ctype=2, ivl=20, stability=20.0, days_since_review=1
        )
        assert _show(plugin, col, card) is None
        assert plugin._overlay.draw(card) == CLEAR_JS
        assert plugin._ctx.ease.adjust_score(card, 1.0) == 1.0

    def test_the_plan_is_kept_per_review(self, plugin, col):
        card = self._cue_card(col)
        first = plugin._plan_for(card)
        assert plugin._plan_for(card) is first
        card.reps += 1
        assert plugin._plan_for(card) is not first

    def test_a_self_asking_or_unconfigured_card_has_no_plan(self, plugin, col):
        assert plugin._plan_for(col.add(2, 2, "Synonym", ctype=0)) is None
        assert plugin._plan_for(col.add(3, 3, "Card 1", note_type="Basic")) is None


class TestTheDescriber:
    def test_a_choice_then_its_pick(self, plugin, col):
        card = col.add(1, 1, "Typed", ctype=0)
        payload = _show(plugin, col, card)
        (status,) = plugin._ctx.ease.describe_all(card)
        assert status.state == "choice" and "right → Good" in status.reason

        _pick(plugin, col, payload["correct"])

        (status,) = plugin._ctx.ease.describe_all(card)
        assert status.state == "picked: Good"


class TestLifecycle:
    def test_off_leaves_no_hook_adjuster_or_handler(self, gui_hooks, col):
        hooks = anki_compat.anki_hooks()
        before = (
            hooks.card_did_render.count(),
            hooks.field_filter.count(),
            gui_hooks.card_will_show.count(),
        )
        plugin = WordMasteryPlugin()
        ctx = _ctx(_ENTRY)
        plugin.on_enable(ctx)
        assert ctx.ease.adjust_score(col.add(1, 1, "Typed", ctype=0), 0.5) == 0.5

        plugin.on_disable(ctx)

        after = (
            hooks.card_did_render.count(),
            hooks.field_filter.count(),
            gui_hooks.card_will_show.count(),
        )
        assert after == before
        assert ctx.ease._adjusters == {} and not ctx.ease.has_transformers()
        assert ctx.web._router.dispatch("omnia:word_mastery:pick:0:1", None) == (
            False,
            None,
        )
