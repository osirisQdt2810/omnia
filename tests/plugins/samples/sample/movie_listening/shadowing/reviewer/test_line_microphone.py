from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.shadowing import ShadowingFeature
from omnia.plugins.samples.sample.movie_listening.shadowing.config import (
    ShadowingNoteType,
    ShadowingSettings,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer import (
    LineMicrophone,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer.line_microphone import (
    VOICE,
)
from omnia.plugins.samples.sample.scope import FeatureScope

CARD = SimpleNamespace(id=5)


class _Practice:
    def __init__(self):
        self.calls = []

    def listen(self, report):
        self.calls.append("listen")
        self.report = report

    def stop(self):
        self.calls.append("stop")

    def cancel(self):
        self.calls.append("cancel")


class _Web:
    def __init__(self):
        self.on = {}

    def add_asset(self, name, asset):
        self.on["asset"] = asset

    def add_dynamic(self, name, **sides):
        self.on["sides"] = sides

    def add_handler(self, name, op, handler):
        self.on[op] = handler

    def remove(self, _name):
        self.on.clear()


@pytest.fixture
def page(monkeypatch):
    sent = []
    monkeypatch.setattr(anki_compat, "reviewer_eval", sent.append)
    monkeypatch.setattr(anki_compat, "current_card", lambda: CARD)
    monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _card: "Films")
    monkeypatch.setattr(anki_compat, "subscribe_hook", lambda *_a: None)
    monkeypatch.setattr(anki_compat, "unsubscribe_hook", lambda *_a: None)
    return sent


@pytest.fixture
def practice():
    made = _Practice()
    services.provide(VOICE, made)
    yield made
    services.revoke(VOICE)


def _microphone(note_type="Films", **settings):
    scope = FeatureScope(
        ShadowingSettings(**settings), {note_type: ShadowingNoteType(enabled=True)}
    )
    return LineMicrophone("shadowing", scope)


def _shown(sent):
    script = sent[-1]
    return json.loads(script[script.index("heard(") + 6 : script.rindex(");")])


class TestOnACard:
    def test_it_starts_with_its_words_and_whether_it_can_hear(self, page, practice):
        script = _microphone(listen_after_line=True).side_js(CARD)

        start = json.loads(script[script.index("(") + 1 : script.rindex(")")])
        assert start["voice"] and start["auto"] and start["card_id"] == 5
        assert start["labels"]["say"] == "Say it"

    def test_another_note_type_gets_nothing(self, page):
        assert _microphone("Else").side_js(CARD) is None


class TestListen:
    def test_the_line_is_heard_and_judged(self, page, practice):
        microphone = _microphone()

        assert microphone.on_listen({"card_id": 5, "text": "Come on now"}, None)["ok"]
        practice.report({"phase": "recording", "text": "", "done": False})
        assert _shown(page)["phase"] == "recording"
        practice.report({"phase": "idle", "text": "come on", "done": True})

        shown = _shown(page)
        assert shown["percent"] == 67
        assert [word["ok"] for word in shown["words"]] == [True, True, False]

    def test_without_voice_answer_it_says_what_to_turn_on(self, page):
        reply = _microphone().on_listen({"card_id": 5, "text": "x"}, None)

        assert not reply["ok"] and "Voice Answer" in reply["error"]

    def test_a_line_of_another_card_is_not_heard(self, page, practice):
        assert not _microphone().on_listen({"card_id": 9, "text": "x"}, None)["ok"]
        assert practice.calls == []

    def test_a_late_word_of_a_line_left_is_dropped(self, page, practice):
        microphone = _microphone()
        microphone.on_listen({"card_id": 5, "text": "Come on"}, None)

        microphone.on_cancel({}, None)
        practice.report({"phase": "idle", "text": "come on", "done": True})

        assert practice.calls == ["listen", "cancel"] and page == []

    def test_done_ends_it_early(self, page, practice):
        microphone = _microphone()
        microphone.on_listen({"card_id": 5, "text": "Come on"}, None)
        microphone.on_stop({}, None)

        assert practice.calls == ["listen", "stop"]

    def test_silence_says_so_and_judges_nothing(self, page, practice):
        _microphone().on_listen({"card_id": 5, "text": "Come on"}, None)
        practice.report({"phase": "idle", "text": "", "done": True, "note": "Nothing"})

        assert _shown(page)["message"] == "Nothing" and "words" not in _shown(page)


class TestLifecycle:
    def test_off_leaves_nothing_on_the_page(self, page):
        web = _Web()
        ctx = SimpleNamespace(web=web)
        scope = FeatureScope(
            ShadowingSettings(), {"Films": ShadowingNoteType(enabled=True)}
        )

        ShadowingFeature().attach(ctx, scope)
        assert {"asset", "sides", "listen", "stop", "cancel"} <= set(web.on)

        ShadowingFeature().detach(ctx)
        assert web.on == {}
