"""The chat opened from the page, its answers read aloud, and closed."""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.assistant_panel import TALK_CAPABILITY
from omnia.plugins.samples.sample.movie_listening.chat.config import (
    SceneChatNoteType,
    SceneChatSettings,
)
from omnia.plugins.samples.sample.movie_listening.chat.talk import ChatDesk, ReplyVoice
from omnia.plugins.samples.sample.movie_listening.chat.talk.desk import NO_PANEL, PANEL
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.scope import FeatureScope
from tests.plugins.samples.sample.movie_listening.chat.talk.test_subject import FIELDS

_ASKED = {"card_id": 7}


class _Note(dict):
    id = 9


class _Scene:
    """A film card on screen, the Assistant's panel, and a voice."""

    def __init__(self, monkeypatch, entry) -> None:
        self.told: list[dict] = []
        self.panel: list = []
        self.said: list = []
        self.stops = 0
        card = types.SimpleNamespace(id=7, note=lambda: _Note(FIELDS))
        self.reviewer = types.SimpleNamespace(card=card)
        window = types.SimpleNamespace(reviewer=self.reviewer)
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: "Film")
        monkeypatch.setattr(
            SceneLink,
            "tell",
            lambda _s, kind, **v: self.told.append({"type": kind, **v}),
        )
        scope = FeatureScope(SceneChatSettings(), {"Film": entry})
        self.desk = ChatDesk(SceneLink(scope), self)  # type: ignore[arg-type]

    def say(self, text, own):
        self.said.append((text, own.voice))

    def stop(self):
        self.stops += 1

    def opened(self, talk):
        self.panel.append(talk)
        return True

    def ask(self):
        return self.desk.open(_ASKED, self.reviewer)


@pytest.fixture
def scene(monkeypatch):
    made = _Scene(monkeypatch, SceneChatNoteType(enabled=True, aloud=True, voice="ann"))
    services.provide(PANEL, made.opened)
    yield made
    services.revoke(PANEL)


class TestOpening:
    def test_the_panel_opens_on_the_scene_and_the_page_knows(self, scene):
        assert scene.ask() == {"ok": True}

        [talk] = scene.panel
        assert talk.note_id == 9 and scene.told == [{"type": "chat", "on": True}]

    def test_the_panel_publishes_the_name_the_chat_asks_for(self):
        assert PANEL == TALK_CAPABILITY

    def test_no_panel_is_said_on_the_card(self, scene):
        services.revoke(PANEL)

        assert scene.ask()["error"] == NO_PANEL and scene.told == []

    def test_a_message_from_a_preview_or_another_card_does_nothing(self, scene):
        assert scene.desk.open(_ASKED, object()) == {"ok": False}
        assert scene.desk.open({"card_id": 8}, scene.reviewer) == {"ok": False}
        assert scene.panel == []


class TestTheTalk:
    def test_an_answer_is_read_aloud_in_its_voice_without_the_correction(self, scene):
        scene.ask()

        scene.panel[0].heard("**Better:** He went.\n\nWhy?")

        assert scene.said == [("Why?", "ann")]

    def test_it_is_silent_unless_asked(self, monkeypatch):
        quiet = _Scene(monkeypatch, SceneChatNoteType(enabled=True))
        services.provide(PANEL, quiet.opened)
        quiet.ask()

        quiet.panel[0].heard("Why?")

        assert quiet.said == []

    def test_the_line_is_the_pages_to_play_and_the_end_is_told(self, scene):
        scene.ask()
        scene.panel[0].asks[-1].act()
        scene.panel[0].ended()

        assert scene.told[1:] == [
            {"type": "chat", "act": "line", "on": True},
            {"type": "chat", "on": False},
        ]
        assert scene.stops == 1

    def test_another_mode_closes_the_panel(self, scene):
        scene.desk.close(_ASKED, scene.reviewer)

        assert scene.panel == [None] and scene.stops == 1


class TestTheVoice:
    @pytest.fixture
    def voice(self, monkeypatch):
        self.jobs, self.played = [], []
        monkeypatch.setattr(
            anki_compat,
            "run_in_background",
            lambda op, on_success, on_failure, **_k: self.jobs.append(
                (op, on_success, on_failure)
            ),
        )
        monkeypatch.setattr(
            anki_compat, "play_audio", lambda data, ext: self.played.append((data, ext))
        )
        monkeypatch.setattr(
            anki_compat, "stop_card_audio", lambda: self.played.append("stopped")
        )
        tts = types.SimpleNamespace(
            synthesize=lambda text, **_k: text.encode(), audio_ext="mp3"
        )
        hub = types.SimpleNamespace(
            tts_speed=lambda: 1.0,
            tts=lambda **_k: tts,
            sound_choice=lambda: AIChoice("edge", "", "", "ann"),
        )
        return ReplyVoice(lambda: hub)

    def _made(self, n):
        op, done, _failed = self.jobs[n]
        done(op())

    def test_it_plays_what_it_made_and_stops_with_the_talk(self, voice):
        voice.say("Why?", AIChoice())
        self._made(0)
        voice.stop()

        assert self.played == [(b"Why?", "mp3"), "stopped"]

    def test_only_the_newest_answer_is_heard(self, voice):
        voice.say("One.", AIChoice())
        voice.say("Two.", AIChoice())
        self._made(0)
        self._made(1)

        assert self.played == [(b"Two.", "mp3")]

    def test_nothing_to_say_or_a_voice_that_fails_is_no_trouble(self, voice):
        voice.say("", AIChoice())
        assert self.jobs == []

        voice.say("One.", AIChoice())
        self.jobs[0][2](RuntimeError("busy"))
        assert self.played == []
