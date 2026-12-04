"""Tests for Conversation View's glue: the button per card and the ``load`` pycmd handler.

Against the real web injector (its router included) and a fake collection on ``aqt.mw``.
"""

from __future__ import annotations

try:  # stdlib on Python 3.11+; the vendored tomli covers 3.10 (same fallback as loader.py)
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 only
    import tomli as tomllib  # type: ignore[no-redef]

import json
import logging
import types
from pathlib import Path

import aqt
import pytest
from anki.errors import NotFoundError

from omnia.core import anki_compat
from omnia.core.reviewer.web_injector import WebInjector, _inject_css_js
from omnia.plugins.thread_view import (
    CLEAR_JS,
    LIB_JS,
    REMOVE_JS,
    ThreadViewPlugin,
)
from omnia.plugins.thread_view.config import ThreadViewSettings


class _Note:
    def __init__(self, nid: int, tags: list[str], **fields: str) -> None:
        self.id = nid
        self.tags = tags
        self._fields = fields

    def items(self):
        return list(self._fields.items())


class _Col:
    """``find_notes`` by an exact tag; records every search and every note read."""

    def __init__(self, notes: list[_Note]) -> None:
        self.notes = {note.id: note for note in notes}
        self.searches: list[str] = []
        self.reads: list[int] = []

    def find_notes(self, query: str) -> list[int]:
        self.searches.append(query)
        tag = query.strip('"').removeprefix("tag:").lower()
        return [
            nid
            for nid, note in self.notes.items()
            if any(
                t.lower() == tag or t.lower().startswith(tag + "::") for t in note.tags
            )
        ]

    def get_note(self, nid: int) -> _Note:
        self.reads.append(nid)
        if nid not in self.notes:
            raise NotFoundError(nid)
        return self.notes[nid]


def _thread() -> list[_Note]:
    return [
        _Note(1, ["thread::amazon", "thread-step::01", "thread-part::1"], Prompt="Why us?", Answer="Because."),
        _Note(2, ["thread::amazon", "thread-step::02", "thread-part::1"], Prompt="A project?", Answer="First, …"),
        _Note(3, ["thread::amazon", "thread-step::02", "thread-part::2"], Prompt="A project?", Answer="", Back="Then …"),
        _Note(4, ["thread::amazon", "thread-step::02"], Prompt="A project?", Answer="Whole answer"),
        _Note(5, ["thread::amazon", "thread-step::03", "thread-part::1"], Prompt="Questions?", Answer="Yes."),
        _Note(6, ["thread::google", "thread-step::01", "thread-part::1"], Prompt="Other", Answer="x"),
        _Note(7, ["vocab"], Front="word"),
    ]  # fmt: skip


@pytest.fixture
def col(monkeypatch) -> _Col:
    collection = _Col(_thread())
    monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=collection), raising=False)
    return collection


def _ctx(settings: ThreadViewSettings, web: WebInjector):
    return types.SimpleNamespace(
        plugin_id="thread_view",
        settings=settings,
        log=logging.getLogger("omnia.test"),
        web=web,
    )


@pytest.fixture
def web() -> WebInjector:
    injector = WebInjector()
    ThreadViewPlugin().on_enable(_ctx(ThreadViewSettings(), injector))
    return injector


def _card(note: _Note):
    return types.SimpleNamespace(id=note.id * 10, note=lambda: note)


def _load(web: WebInjector, message: str):
    handled, result = web._on_js_message((False, None), message, None)
    assert handled is True
    return result


def _drawn(js: str) -> dict:
    start = js.index("render(") + len("render(")
    return json.loads(js[start : js.rindex(");")])


class TestRegistration:
    def test_is_a_reviewing_card_on_by_default_with_a_guide(self):
        from omnia.core.registry import get_registered

        cls = get_registered()["thread_view"]
        assert cls is ThreadViewPlugin
        assert (cls.group, cls.guide, cls.name) == (
            "Reviewing",
            "thread-view",
            "Conversation View",
        )
        assert cls.enabled_by_default is True
        assert cls.always_on is False

    def test_the_example_config_mirrors_the_model_defaults(self):
        example = Path(__file__).resolve().parents[3] / "config/features.example.toml"
        section = tomllib.loads(example.read_text(encoding="utf-8"))["thread_view"]
        assert section == ThreadViewSettings().dict()

    def test_the_settings_form_is_derived_from_the_model(self):
        keys = [field.key for field in ThreadViewPlugin().config_schema()]
        assert keys == list(ThreadViewSettings.__fields__)


class TestTheButton:
    def test_the_stylesheet_and_library_go_in_on_both_sides(self, web):
        for side in ("question", "answer"):
            js = web.collect_js(side)
            assert "omnia-style-thread_view" in js
            assert LIB_JS in js

    def test_a_thread_card_gets_the_button_for_its_note_and_side(self, web):
        note = _thread()[1]
        payload = _drawn(web._dynamic_js("answer", _card(note)))
        assert (payload["note_id"], payload["side"], payload["position"]) == (
            2,
            "answer",
            "top_left",
        )
        assert payload["labels"]["you"] == "You:"

    def test_a_variant_without_a_part_tag_still_gets_the_button(self, web):
        assert "render(" in web._dynamic_js("question", _card(_thread()[3]))

    def test_any_other_card_takes_the_button_away(self, web):
        assert web._dynamic_js("question", _card(_thread()[6])) == CLEAR_JS

    def test_drawing_reads_no_collection(self, web, col):
        web._dynamic_js("question", _card(_thread()[1]))
        assert (col.searches, col.reads) == ([], [])

    def test_the_corner_comes_from_the_settings(self):
        injector = WebInjector()
        settings = ThreadViewSettings(position="bottom_right")
        ThreadViewPlugin().on_enable(_ctx(settings, injector))
        js = injector._dynamic_js("question", _card(_thread()[0]))
        assert _drawn(js)["position"] == "bottom_right"


class TestLoad:
    def test_returns_the_threads_turns_with_one_search(self, web, col):
        reply = _load(web, "omnia:thread_view:load:2:question")

        assert col.searches == ['"tag:thread::amazon"']
        assert sorted(set(col.reads)) == [1, 2, 3, 4, 5]
        assert reply["ok"] is True
        assert [t["step"] for t in reply["turns"]] == [1, 2, 3]
        project = reply["turns"][1]
        assert project["current"] is True
        assert project["questions"] == ["A project?"]
        assert [p["text"] for p in project["parts"]] == ["First, …", "Then …"]
        assert [p["hidden"] for p in project["parts"]] == [True, True]
        assert reply["turns"][2]["hidden"] is True

    def test_the_answer_side_shows_this_cards_part(self, web, col):
        reply = _load(web, "omnia:thread_view:load:2:answer")
        assert [p["hidden"] for p in reply["turns"][1]["parts"]] == [False, True]

    def test_show_later_turns_comes_from_the_settings(self, col):
        injector = WebInjector()
        settings = ThreadViewSettings(show_later_turns=True)
        ThreadViewPlugin().on_enable(_ctx(settings, injector))
        reply = _load(injector, "omnia:thread_view:load:2:answer")
        assert reply["turns"][2]["hidden"] is False

    def test_prefixes_come_from_the_settings(self, monkeypatch):
        collection = _Col(
            [
                _Note(1, ["conv::a", "turn::1", "piece::1"], Front="Q", Reply="R"),
                _Note(2, ["conv::a", "turn::2", "piece::1"], Front="Q2", Reply="R2"),
            ]
        )
        monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=collection))
        injector = WebInjector()
        settings = ThreadViewSettings(
            thread_prefix="conv::",
            step_prefix="turn::",
            part_prefix="piece::",
            question_field="Front",
            answer_field="Reply",
        )
        ThreadViewPlugin().on_enable(_ctx(settings, injector))
        reply = _load(injector, "omnia:thread_view:load:1:answer")
        assert collection.searches == ['"tag:conv::a"']
        assert [t["questions"] for t in reply["turns"]] == [["Q"], ["Q2"]]

    def test_a_deleted_note_says_so(self, web, col):
        reply = _load(web, "omnia:thread_view:load:99:question")
        assert reply == {"ok": False, "error": "This note no longer exists."}
        assert col.searches == []

    def test_a_note_no_longer_in_a_thread_says_so(self, web, col):
        reply = _load(web, "omnia:thread_view:load:7:question")
        assert reply["ok"] is False
        assert "no longer in a thread" in reply["error"]

    def test_a_malformed_message_is_refused_without_reading(self, web, col):
        reply = _load(web, "omnia:thread_view:load:abc")
        assert reply["ok"] is False
        assert (col.searches, col.reads) == ([], [])

    def test_a_collection_error_is_logged_and_answered(self, web, monkeypatch, caplog):
        def boom(_nid):
            raise RuntimeError("closed")

        monkeypatch.setattr(anki_compat, "get_note_or_none", boom)
        with caplog.at_level(logging.ERROR):
            reply = _load(web, "omnia:thread_view:load:2:question")
        assert reply == {"ok": False, "error": "Could not load the conversation."}
        assert "thread_view" in caplog.text


class TestTeardown:
    def test_disable_removes_everything_it_added(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        injector = WebInjector()
        ctx = _ctx(ThreadViewSettings(), injector)
        plugin = ThreadViewPlugin()
        plugin.on_enable(ctx)

        plugin.on_disable(ctx)

        assert injector.collect_js("question") == ""
        assert injector._dynamic_js("question", _card(_thread()[0])) == ""
        assert injector._router.dispatch("omnia:thread_view:load:1", None) == (
            False,
            None,
        )
        assert evals == [REMOVE_JS]

    def test_the_library_removes_the_injectors_stylesheet(self):
        # The style id is the web injector's (omnia-style-<plugin id>); thread.js names it.
        assert "omnia-style-thread_view" in _inject_css_js("thread_view", "x")
        assert '"omnia-style-thread_view"' in LIB_JS
