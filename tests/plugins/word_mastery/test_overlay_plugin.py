"""The answer overlay's glue: what the web injector draws, the typed check, the lifecycle."""

from __future__ import annotations

import json
import types

import pytest
from mastery_fakes import NOW, FakeCollection

from omnia.core import anki_compat
from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.web_injector import WebInjector
from omnia.plugins.word_mastery import WordMasteryPlugin
from omnia.plugins.word_mastery.config import WordMasterySettings
from omnia.plugins.word_mastery.overlay import CLEAR_JS, REMOVE_JS

_ENTRY = {
    "enabled": True,
    "relation_templates": ["Synonym"],
    "truth_templates": ["Typed"],
    "answer_field": "Phrasal",
    "cue_field": "Meaning",
}
# Every note's answer, by note id: the pool the distractors come from.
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
    return types.SimpleNamespace(
        settings=WordMasterySettings.parse_obj({"note_types": {"Vocab": entry}}),
        log=__import__("logging").getLogger("test"),
        ease=EasePipeline(),
        web=WebInjector(),
        config=_Config(),
    )


@pytest.fixture
def col(monkeypatch) -> FakeCollection:
    collection = FakeCollection()
    window = types.SimpleNamespace(
        col=collection,
        reviewer=types.SimpleNamespace(card=None, web=None),
    )
    collection.window = window
    collection.reads = []  # (note type, fields) per pool read
    collection.front = "{{Meaning}}"
    monkeypatch.setattr("time.time", lambda: NOW)
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    monkeypatch.setattr(
        anki_compat, "note_type_typed_template_names", lambda _name: ["Typed"]
    )
    monkeypatch.setattr(
        anki_compat,
        "card_note_fields",
        lambda card: {"Phrasal": _ANSWERS[card.nid], "Meaning": "<b>từ bỏ</b>"},
    )

    def field_values(note_type, fields, **_kw):
        collection.reads.append((note_type, list(fields)))
        return [(nid, {"Phrasal": text}) for nid, text in _ANSWERS.items()]

    monkeypatch.setattr(anki_compat, "note_type_field_values", field_values)
    monkeypatch.setattr(
        anki_compat, "card_template_sources", lambda _card: (collection.front, "")
    )
    monkeypatch.setattr(anki_compat, "run_collection_op", lambda *a, **k: None)
    monkeypatch.setattr(anki_compat, "single_shot", lambda *_a: None)
    return collection


def _enable(entry: dict = _ENTRY) -> WordMasteryPlugin:
    plugin = WordMasteryPlugin()
    plugin.on_enable(_ctx(entry))
    return plugin


@pytest.fixture
def plugin(gui_hooks, col):
    instance = _enable()
    yield instance
    if instance._ctx is not None:
        instance.on_disable(instance._ctx)


def _question_js(plugin, card) -> str:
    return plugin._ctx.web._dynamic_js("question", card)


def _drawn(js: str) -> dict:
    assert js.startswith(_RENDER), js
    return json.loads(js[len(_RENDER) : -2])


def _new_card(col, cid=1, nid=1, template="Typed"):
    return col.add(cid, nid, template, ctype=0)


def _known_card(col, cid=1, nid=1, template="Typed", days=1):
    """A review card with S = 30 days, ``days`` after its review: R decides the format."""
    return col.add(
        cid, nid, template, ctype=2, ivl=30, stability=30.0, days_since_review=days
    )


class TestRegistration:
    def test_no_answer_field_registers_nothing(self, gui_hooks, col):
        plugin = _enable({"enabled": True, "truth_templates": ["Typed"]})
        assert "word_mastery" not in plugin._ctx.web._assets
        assert "word_mastery" not in plugin._ctx.web._dynamic
        handled, _ = plugin._ctx.web._router.dispatch(
            'omnia:{"plugin": "word_mastery", "op": "check", "data": {}}', None
        )
        assert not handled

    def test_switched_off_registers_nothing(self, gui_hooks, col):
        plugin = _enable({**_ENTRY, "overlay": False})
        assert "word_mastery" not in plugin._ctx.web._assets

    def test_the_stylesheet_and_library_are_injected_on_both_sides(self, plugin):
        for side in ("question", "answer"):
            js = plugin._ctx.web.collect_js(side)
            assert "omnia-style-word_mastery" in js
            assert "window.omniaOverlay = {" in js


class TestQuestionSide:
    def test_a_new_card_gets_a_choice_from_the_other_notes(self, plugin, col):
        payload = _drawn(_question_js(plugin, _new_card(col)))
        assert payload["kind"] == "choice" and payload["card_id"] == 1
        assert payload["options"][payload["correct"]] == "give up"
        assert sorted(payload["options"]) == [
            "give away",
            "give in",
            "give out",
            "give up",
        ]

    def test_a_card_due_for_cued_shows_the_cue_field_as_plain_text(self, plugin, col):
        # S = 30 days, 60 days later: R about 0.83, between cued (0.75) and produce (0.90).
        payload = _drawn(_question_js(plugin, _known_card(col, days=60)))
        assert payload == {**payload, "kind": "cued", "cue": "từ bỏ"}

    def test_a_card_due_for_produce_gets_a_box(self, plugin, col):
        payload = _drawn(_question_js(plugin, _known_card(col, days=1)))
        assert payload["kind"] == "produce"

    def test_no_second_box_on_a_card_with_its_own(self, plugin, col):
        col.front = "{{Meaning}} {{type:Phrasal}}"
        assert _question_js(plugin, _known_card(col, days=1)) == CLEAR_JS

    def test_relation_cards_get_no_panel(self, plugin, col):
        assert _question_js(plugin, _new_card(col, template="Synonym")) == CLEAR_JS

    def test_a_card_type_switched_off_gets_no_panel(self, gui_hooks, col):
        plugin = _enable({**_ENTRY, "overlay_templates": {"Typed": False}})
        assert _question_js(plugin, _new_card(col)) == CLEAR_JS

    def test_the_answer_side_clears_the_panel(self, plugin, col):
        assert plugin._ctx.web._dynamic_js("answer", _new_card(col)) == CLEAR_JS

    def test_a_failure_clears_the_panel_and_is_logged(
        self, plugin, col, monkeypatch, caplog
    ):
        def broken(_card):
            raise RuntimeError("boom")

        monkeypatch.setattr(anki_compat, "card_note_fields", broken)
        assert _question_js(plugin, _new_card(col)) == CLEAR_JS
        assert "answer overlay" in caplog.text

    def test_the_pool_is_read_once_and_leaves_out_the_cards_own_note(
        self, plugin, col, gui_hooks
    ):
        _question_js(plugin, _new_card(col, cid=1, nid=1))
        payload = _drawn(_question_js(plugin, _new_card(col, cid=2, nid=2)))
        assert col.reads == [("Vocab", ["Phrasal"])]
        assert payload["options"][payload["correct"]] == "give in"
        assert sorted(payload["options"]).count("give in") == 1

        gui_hooks.reviewer_will_end.fire()
        _question_js(plugin, _new_card(col, cid=3, nid=3))
        assert len(col.reads) == 2


class TestTypedCheck:
    def _check(self, plugin, col, typed, sender="reviewer", card_id=1, show=True):
        card = _known_card(col, days=1)
        if show:
            _question_js(plugin, card)
        col.window.reviewer.card = card
        message = "omnia:" + json.dumps(
            {
                "plugin": "word_mastery",
                "op": "check",
                "data": {"typed": typed, "card_id": card_id, "elapsed_ms": 4000},
            }
        )
        context = col.window.reviewer if sender == "reviewer" else sender
        handled, result = plugin._ctx.web._router.dispatch(message, context)
        assert handled
        return card, result

    def test_a_right_answer_is_staged_as_good(self, plugin, col):
        card, result = self._check(plugin, col, " Give UP! ")
        assert result == {"ok": True, "ease": 3, "correct": True, "answer": "give up"}
        assert plugin._ctx.ease.compute_ease(card, 1) == 3

    def test_a_wrong_answer_is_staged_as_again(self, plugin, col):
        card, result = self._check(plugin, col, "give in")
        assert result["ok"] and result["correct"] is False
        assert plugin._ctx.ease.compute_ease(card, 3) == 1

    def test_refused_from_the_previewer(self, plugin, col):
        card, result = self._check(plugin, col, "give up", sender=object())
        assert result["ok"] is False
        assert plugin._ctx.ease.compute_ease(card, 3) == 3

    def test_refused_for_another_card(self, plugin, col):
        _card, result = self._check(plugin, col, "give up", card_id=999)
        assert result == {"ok": False, "error": "score is for another card"}

    def test_refused_when_no_typed_question_was_drawn(self, plugin, col):
        _card, result = self._check(plugin, col, "give up", show=False)
        assert result["ok"] is False

    def test_a_drawn_quiz_is_described_as_awaiting_its_answer(self, plugin, col):
        card = _new_card(col)
        _question_js(plugin, card)
        [status] = plugin._ctx.ease.describe_all(card)
        assert status.state == "waiting for a quiz answer"

    def test_a_cued_panel_is_not_a_quiz(self, plugin, col):
        card = _known_card(col, days=60)
        _question_js(plugin, card)
        assert plugin._ctx.ease.describe_all(card) == []


class TestChoiceScore:
    def test_the_choice_click_reports_through_the_score_seam(self, plugin, col):
        card = _new_card(col)
        _question_js(plugin, card)
        col.window.reviewer.card = card
        handled, result = plugin._ctx.web._router.dispatch(
            "omnia:word_mastery:score:1:1:2500:1", col.window.reviewer
        )
        assert handled and result == {"ok": True, "ease": 3}


class TestLifecycle:
    def test_disable_removes_the_panel_and_every_handler(
        self, gui_hooks, col, monkeypatch
    ):
        evaluated: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evaluated.append)
        plugin = _enable()
        ctx = plugin._ctx

        plugin.on_disable(ctx)

        assert evaluated == [REMOVE_JS]
        assert "word_mastery" not in ctx.web._assets
        assert "word_mastery" not in ctx.web._dynamic
        handled, _ = ctx.web._router.dispatch(
            'omnia:{"plugin": "word_mastery", "op": "check", "data": {}}', None
        )
        assert not handled
