"""The reviewer glue: the button per card and the panel's ``load`` handler.

Against the real web injector (its router included) and a fake collection on ``aqt.mw``. The
scope switches the feature on for the note type of the fake notes, "Interview Speaking".
"""

from __future__ import annotations

import json
import logging
import types

import aqt
import pytest
from anki.errors import NotFoundError

from omnia.core.reviewer.placement.corner import corner_css
from omnia.core.reviewer.web_injector import WebInjector, _inject_css_js
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.conversation_view.config import (
    ConversationViewNoteType,
    ConversationViewSettings,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer import (
    ThreadReviewer,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer import (
    panel as thread_reviewer,
)
from omnia.plugins.samples.sample.scope import FeatureScope

_INTERVIEW = "Interview Speaking"


class _Note:
    def __init__(
        self, nid: int, tags: list[str], note_type: str = _INTERVIEW, **fields: str
    ) -> None:
        self.id = nid
        self.tags = tags
        self._note_type = note_type
        self._fields = fields

    def items(self):
        return list(self._fields.items())

    def cards(self):
        return []

    def note_type(self):
        return {"name": self._note_type}


def _scope(
    settings: ConversationViewSettings | None = None,
    **entries: ConversationViewNoteType,
) -> FeatureScope:
    """On for Interview Speaking (default fields), plus ``entries`` by note type name."""
    on = {_INTERVIEW: ConversationViewNoteType(enabled=True), **entries}
    settings = settings or ConversationViewSettings()
    return FeatureScope(
        settings, on, ConversationViewNoteType.parse_obj(settings.dict())
    )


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
        _Note(1, ["thread::mock", "thread-step::01", "thread-part::1"], Prompt="Why us?", Answer="Because."),
        _Note(2, ["thread::mock", "thread-step::02", "thread-part::1"], Prompt="A project?", Answer="First, …"),
        _Note(3, ["thread::mock", "thread-step::02", "thread-part::2"], Prompt="A project?", Answer="", Back="Then …"),
        _Note(4, ["thread::mock", "thread-step::02"], Prompt="A project?", Answer="Whole answer"),
        _Note(5, ["thread::mock", "thread-step::03", "thread-part::1"], Prompt="Questions?", Answer="Yes."),
        _Note(6, ["thread::drill", "thread-step::01", "thread-part::1"], Prompt="Other", Answer="x"),
        _Note(7, ["vocab"], Front="word"),
    ]  # fmt: skip


@pytest.fixture
def col(monkeypatch) -> _Col:
    collection = _Col(_thread())
    monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=collection), raising=False)
    return collection


@pytest.fixture
def web() -> WebInjector:
    injector = WebInjector()
    ThreadReviewer(_scope()).attach(injector, "thread_view")
    return injector


def _card(note: _Note):
    return types.SimpleNamespace(
        id=note.id * 10, note=lambda: note, note_type=note.note_type
    )


def _load(web: WebInjector, message: str):
    handled, result = web._on_js_message((False, None), message, None)
    assert handled is True
    return result


def _drawn(js: str) -> dict:
    start = js.index("render(") + len("render(")
    return json.loads(js[start : js.rindex(");")])


class TestTheButton:
    def test_the_stylesheet_and_library_go_in_on_both_sides(self, web):
        for side in ("question", "answer"):
            js = web.collect_js(side)
            assert "omnia-style-thread_view" in js
            assert thread_reviewer._LIB_JS in js

    def test_the_script_starts_with_the_card_slot_library(self):
        from omnia.core.reviewer.placement.card_slot import SLOT_JS

        assert thread_reviewer._LIB_JS.startswith(SLOT_JS)

    def test_the_stylesheet_starts_with_the_shared_corner_placement(self):
        css = thread_reviewer._CSS
        assert css.startswith(corner_css("#omnia-thread-view", "omnia-tv--"))
        assert css.count("44px") == 2  # thread.css restates no offset

    def test_a_thread_card_gets_the_button_for_its_note_and_side(self, web):
        note = _thread()[1]
        payload = _drawn(web._dynamic_js("answer", _card(note)))
        assert (payload["note_id"], payload["side"], payload["slot"]) == (
            2,
            "answer",
            True,
        )
        assert payload["labels"]["you"] == "You:"

    def test_a_variant_without_a_part_tag_still_gets_the_button(self, web):
        assert "render(" in web._dynamic_js("question", _card(_thread()[3]))

    def test_a_note_listing_follow_ups_gets_the_button_outside_a_thread(self, web):
        lone = _Note(9, ["topic::x"], Prompt="Main?", FollowUps="Why? || How?")
        assert "render(" in web._dynamic_js("question", _card(lone))

    def test_any_other_card_takes_the_button_away(self, web):
        assert (
            web._dynamic_js("question", _card(_thread()[6]))
            == thread_reviewer._CLEAR_JS
        )

    def test_a_note_type_the_feature_is_off_for_gets_no_button(self, web):
        # Its tags say "thread", but the learner has not switched the feature on there.
        other = _Note(8, ["thread::mock", "thread-step::01"], note_type="Basic")
        assert web._dynamic_js("question", _card(other)) == thread_reviewer._CLEAR_JS

    def test_drawing_reads_no_collection(self, web, col):
        web._dynamic_js("question", _card(_thread()[1]))
        assert (col.searches, col.reads) == ([], [])

    def test_the_corner_comes_from_the_settings(self):
        injector = WebInjector()
        settings = ConversationViewSettings(position="bottom_right")
        ThreadReviewer(_scope(settings)).attach(injector, "thread_view")
        js = injector._dynamic_js("question", _card(_thread()[0]))
        assert (_drawn(js)["slot"], _drawn(js)["corner"]) == (False, "bottom_right")


class TestLoad:
    def test_returns_the_whole_transcript_with_one_search(self, web, col):
        reply = _load(web, "omnia:thread_view:load:2:question")

        assert col.searches == ['"tag:thread::mock"']
        assert sorted(set(col.reads)) == [1, 2, 3, 4, 5]
        assert (reply["ok"], reply["kind"], reply["practice"]) == (
            True,
            "conversation",
            False,
        )
        assert [s["title"] for s in reply["steps"]] == ["Turn 1", "Turn 2", "Turn 3"]
        project = reply["steps"][1]
        assert project["current"] is True
        assert project["questions"] == ["A project?"]
        assert [p["text"] for p in project["parts"]] == ["First, …", "Then …"]
        # This card's part waits; the rest of the transcript is shown by default.
        assert [p["hidden"] for p in project["parts"]] == [True, False]
        assert reply["steps"][2]["hidden"] is False

    def test_the_answer_side_shows_this_cards_part(self, web, col):
        reply = _load(web, "omnia:thread_view:load:2:answer")
        assert [p["hidden"] for p in reply["steps"][1]["parts"]] == [False, False]

    def test_show_later_turns_off_hides_what_follows(self, col):
        injector = WebInjector()
        settings = ConversationViewSettings(show_later_turns=False)
        ThreadReviewer(_scope(settings)).attach(injector, "thread_view")
        reply = _load(injector, "omnia:thread_view:load:2:answer")
        assert reply["steps"][2]["hidden"] is True

    def test_a_note_listing_follow_ups_is_its_own_conversation(self, monkeypatch):
        lone = _Note(9, ["topic::x"], Prompt="Main?", Answer="A.", FollowUps="Why?")
        collection = _Col([lone])
        monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=collection))
        injector = WebInjector()
        ThreadReviewer(_scope()).attach(injector, "thread_view")

        reply = _load(injector, "omnia:thread_view:load:9:answer")

        assert collection.searches == []
        assert [s["questions"] for s in reply["steps"]] == [["Main?"], ["Why?"]]
        assert [s["answered"] for s in reply["steps"]] == [True, False]

    def test_a_mock_shows_its_scenario_rubric_and_pushbacks(self, monkeypatch):
        notes = [
            _Note(1, ["thread::m", "thread-step::01"], Prompt="Design it.", MockCard="45", Back="clarify || size", FollowUps="Shard? || Fails?"),
            _Note(2, ["thread::m", "thread-step::02"], Prompt="Shard?", Answer="By user."),
            _Note(3, ["thread::m", "thread-step::03"], Prompt="Other mock", MockCard="30"),
        ]  # fmt: skip
        monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=_Col(notes)))
        injector = WebInjector()
        ThreadReviewer(_scope()).attach(injector, "thread_view")

        reply = _load(injector, "omnia:thread_view:load:1:answer")

        assert reply["kind"] == "mock"
        assert (reply["scenario"], reply["rubric"]) == (
            "Design it.",
            ["clarify", "size"],
        )
        assert [s["questions"] for s in reply["steps"]] == [["Shard?"], ["Fails?"]]
        assert 3 not in [s["noteId"] for s in reply["steps"]]
        assert [s["answered"] for s in reply["steps"]] == [True, False]

    def test_prefixes_come_from_the_settings_and_fields_from_the_entry(
        self, monkeypatch
    ):
        collection = _Col(
            [
                _Note(1, ["conv::a", "turn::1", "piece::1"], Front="Q", Reply="R"),
                _Note(2, ["conv::a", "turn::2", "piece::1"], Front="Q2", Reply="R2"),
            ]
        )
        monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=collection))
        injector = WebInjector()
        settings = ConversationViewSettings(
            thread_prefix="conv::", step_prefix="turn::", part_prefix="piece::"
        )
        entry = ConversationViewNoteType(
            enabled=True, question_field="Front", answer_field="Reply"
        )
        ThreadReviewer(_scope(settings, **{_INTERVIEW: entry})).attach(
            injector, "thread_view"
        )
        reply = _load(injector, "omnia:thread_view:load:1:answer")
        assert collection.searches == ['"tag:conv::a"']
        assert [s["questions"] for s in reply["steps"]] == [["Q"], ["Q2"]]

    def test_each_note_is_read_with_its_own_note_types_fields(self, monkeypatch):
        # A thread may span note types: each note's question and answer come from the fields
        # its own note type's entry names, and a note type without one reads the fallback.
        collection = _Col(
            [
                _Note(1, ["thread::m", "thread-step::1", "thread-part::1"], Prompt="Q1", Answer="A1"),
                _Note(2, ["thread::m", "thread-step::2", "thread-part::1"], "Basic", Front="Q2", Back="A2"),
                _Note(3, ["thread::m", "thread-step::3", "thread-part::1"], "Other", Ask="Q3", Say="A3"),
            ]
        )  # fmt: skip
        monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=collection))
        settings = ConversationViewSettings(question_field="Ask", answer_field="Say")
        basic = ConversationViewNoteType(
            enabled=True, question_field="Front", answer_field="Back"
        )
        injector = WebInjector()
        ThreadReviewer(_scope(settings, Basic=basic)).attach(injector, "thread_view")

        reply = _load(injector, "omnia:thread_view:load:1:answer")

        assert [s["questions"] for s in reply["steps"]] == [["Q1"], ["Q2"], ["Q3"]]
        assert [s["parts"][0]["text"] for s in reply["steps"]] == ["A1", "A2", "A3"]

    def test_quotes_and_backslashes_cannot_end_the_search_term(self, monkeypatch):
        collection = _Col([_Note(1, ['thread::a"b\\c', "thread-step::1"], Prompt="Q")])
        monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=collection))
        injector = WebInjector()
        ThreadReviewer(_scope()).attach(injector, "thread_view")
        _load(injector, "omnia:thread_view:load:1:question")
        assert collection.searches == ['"tag:thread::a\\"b\\\\c"']

    def test_a_deleted_note_says_so(self, web, col):
        reply = _load(web, "omnia:thread_view:load:99:question")
        assert reply == {"ok": False, "error": "This note no longer exists."}
        assert col.searches == []

    def test_a_note_no_longer_in_a_conversation_says_so(self, web, col):
        reply = _load(web, "omnia:thread_view:load:7:question")
        assert reply["ok"] is False
        assert "no longer in a conversation" in reply["error"]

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


class TestDetach:
    def test_removes_everything_attach_added(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        monkeypatch.setattr(anki_compat, "current_card", lambda: None)
        injector = WebInjector()
        ThreadReviewer(_scope()).attach(injector, "thread_view")

        ThreadReviewer.detach(injector, "thread_view")

        assert injector.collect_js("question") == ""
        assert injector._dynamic_js("question", _card(_thread()[0])) == ""
        assert injector._router.dispatch("omnia:thread_view:load:1", None) == (
            False,
            None,
        )
        assert evals == [thread_reviewer._REMOVE_JS]

    def test_the_library_removes_the_injectors_stylesheet(self):
        # The style id is the web injector's (omnia-style-<plugin id>); thread.js names it.
        assert "omnia-style-thread_view" in _inject_css_js("thread_view", "x")
        assert '"omnia-style-thread_view"' in thread_reviewer._LIB_JS
