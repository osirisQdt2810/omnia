"""The ``say`` op: what a card gets back, and the event once a missing sound is made."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.reviewing.word_sound.saying import WordSayer
from tests.core.intelligence.speech.word_sound.fakes import (
    FakeSoundBridge,
    FakeSoundHub,
)


class _Rig:
    def __init__(self, tmp_path) -> None:
        self.hub = FakeSoundHub()
        self.bridge = FakeSoundBridge(tmp_path / "collection.media")
        self.sayer = WordSayer(lambda: self.hub, self.bridge)

    def say(self, text, **more) -> dict:
        return self.sayer.say({"text": text, **more})

    def events(self) -> list[dict]:
        """The ``detail`` of each event the page heard."""
        start = 'window.dispatchEvent(new CustomEvent("omnia:word-sound", {detail: '
        assert all(js.startswith(start) for js in self.bridge.evals)
        return [json.loads(js[len(start) : -len("}));")]) for js in self.bridge.evals]


@pytest.fixture
def rig(tmp_path) -> _Rig:
    return _Rig(tmp_path)


class TestSay:
    def test_a_kept_sound_is_answered_at_once(self, rig):
        (rig.bridge.media / "_omnia_tts_medley.mp3").write_bytes(b"ID3")

        assert rig.say("Medley", lang="en") == {"file": "_omnia_tts_medley.mp3"}
        assert rig.bridge.deferred == [] and rig.bridge.evals == []

    def test_a_missing_one_is_made_and_the_page_is_told(self, rig):
        assert rig.say("medley", lang="en") == {"file": "", "making": True}
        assert rig.bridge.evals == []

        rig.bridge.run_deferred()

        assert rig.events() == [{"text": "medley", "file": "_omnia_tts_medley.mp3"}]
        assert rig.bridge.tooltips == []
        assert rig.say("medley") == {"file": "_omnia_tts_medley.mp3"}

    def test_each_who_joined_hears_its_own_text_exactly_as_sent(self, rig):
        rig.say(" Medley ")
        assert rig.say("medley") == {"file": "", "making": True}

        rig.bridge.run_deferred()

        assert [e["text"] for e in rig.events()] == [" Medley ", "medley"]
        assert [s[0] for s in rig.hub.spoken] == ["Medley"]

    def test_each_screen_that_asked_is_told_itself(self, rig):
        rig.sayer.say({"text": "medley"}, "reviewer")
        rig.sayer.say({"text": "medley"}, "previewer")

        rig.bridge.run_deferred()

        assert rig.bridge.asked_from == ["reviewer", "previewer"]

    def test_a_failure_is_an_empty_file_and_a_tooltip(self, rig):
        rig.hub.fail = True
        rig.say("medley")

        rig.bridge.run_deferred()

        assert rig.events() == [{"text": "medley", "file": ""}]
        assert len(rig.bridge.tooltips) == 1 and "medley" in rig.bridge.tooltips[0]

    def test_no_voice_to_choose_is_answered_at_once(self, rig):
        rig.hub.choice = None

        assert rig.say("medley") == {"file": ""}
        assert rig.bridge.evals == [] and len(rig.bridge.tooltips) == 1

    def test_quotes_in_the_text_stay_text(self, rig):
        text = """it's "so" </script>\u2028"""
        rig.say(text)

        rig.bridge.run_deferred()

        assert rig.events()[0]["text"] == text
        assert "\u2028" not in rig.bridge.evals[0]

    @pytest.mark.parametrize(
        "data",
        [
            None,
            "medley",
            {},
            {"args": ["medley"]},
            {"text": 3},
            {"text": "  "},
            {"text": "?"},
            {"text": "a" * 201},
        ],
    )
    def test_any_other_shape_has_no_sound(self, rig, data):
        assert rig.sayer.say(data) == {"file": ""}
        assert rig.bridge.deferred == [] and rig.bridge.tooltips == []
