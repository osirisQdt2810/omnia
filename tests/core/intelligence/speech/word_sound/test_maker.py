"""A word's sound: found in the media folder, else made once under its name."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from omnia.core.intelligence.providers.presets import AUTO_VOICES, AIChoice
from omnia.core.intelligence.speech.word_sound import WordSounds
from tests.core.intelligence.speech.word_sound.fakes import (
    FakeSoundBridge,
    FakeSoundHub,
)


class _Rig:
    def __init__(self, tmp_path: Path) -> None:
        self.hub = FakeSoundHub()
        self.bridge = FakeSoundBridge(tmp_path / "collection.media")
        self.sounds = WordSounds(lambda: self.hub, self.bridge)
        self.heard: list = []

    def get(self, text: str, language: str = "en", *, make: bool = True) -> None:
        self.sounds.get(text, language, self.heard.append, make=make)


@pytest.fixture
def rig(tmp_path) -> _Rig:
    return _Rig(tmp_path)


class TestWordSounds:
    def test_a_kept_file_is_found_and_nothing_is_made(self, rig):
        kept = rig.bridge.media / "_omnia_tts_medley.mp3"
        kept.write_bytes(b"ID3mine")

        rig.get("Medley")

        assert rig.sounds.find(" medley ") == kept and rig.heard == [kept]
        assert rig.bridge.deferred == []

    def test_a_missing_one_is_made_under_its_name(self, rig):
        assert rig.sounds.find("ice cream") is None
        rig.get("ice cream")
        assert rig.heard == []

        rig.bridge.run_deferred()

        made = rig.bridge.media / "_omnia_tts_ice_cream.mp3"
        assert rig.heard == [made] and made.read_bytes() == b"ID3ice cream"
        assert rig.hub.spoken == [("ice cream", "en", None, 1.0)]

    def test_two_asking_for_one_file_share_one_making(self, rig):
        rig.get("Medley")
        rig.get("medley")
        assert len(rig.bridge.deferred) == 1

        rig.bridge.run_deferred()

        assert len(rig.hub.spoken) == 1 and rig.heard[0] == rig.heard[1]

    def test_two_features_asking_for_one_word_share_one_making(self, rig):
        other = FakeSoundHub(AIChoice(provider="edge_tts"))
        heard: list = []
        WordSounds(lambda: other, rig.bridge).get("Medley", "en", heard.append)
        rig.get("medley")

        rig.bridge.run_deferred()

        made = rig.bridge.media / "_omnia_tts_medley.mp3"
        assert heard == rig.heard == [made]
        assert list(rig.bridge.media.iterdir()) == [made]
        assert rig.hub.spoken == [] and len(other.spoken) == 1

    def test_a_file_that_came_while_making_is_the_sound(self, rig):
        rig.get("medley")
        synced = rig.bridge.media / "_omnia_tts_medley.mp3"
        synced.write_bytes(b"ID3 from another machine")

        rig.bridge.run_deferred()

        assert rig.heard == [synced] and list(rig.bridge.media.iterdir()) == [synced]
        assert synced.read_bytes() == b"ID3 from another machine"

    def test_an_asker_that_fails_does_not_cost_the_others_the_sound(self, rig):
        def broken(_path) -> None:
            raise RuntimeError("its card is gone")

        rig.sounds.get("medley", "en", broken)
        rig.get("medley")

        rig.bridge.run_deferred()

        assert len(rig.heard) == 1 and rig.heard[0].is_file()

    def test_a_making_that_cannot_start_leaves_nobody_waiting(self, rig, monkeypatch):
        def closing(*_args) -> None:
            raise AttributeError("no main window")

        with monkeypatch.context() as patch:
            patch.setattr(rig.bridge, "run_in_background", closing)
            rig.get("medley")
        rig.get("medley")
        rig.bridge.run_deferred()

        assert rig.heard[0] is None and rig.heard[1].is_file()

    def test_a_failure_answers_none_and_the_next_ask_tries_again(self, rig):
        rig.hub.fail = True
        rig.get("medley")
        rig.bridge.run_deferred()
        rig.hub.fail = False
        rig.get("medley")
        rig.bridge.run_deferred()

        assert rig.heard[0] is None and rig.heard[1].is_file()

    def test_auto_detect_speaks_in_the_languages_voice(self, rig):
        rig.hub.choice = AIChoice(voice=AUTO_VOICES)
        rig.hub.auto["vi"] = ("edge_tts", "vi-VN-HoaiMyNeural")

        rig.get("dũng cảm", "vi")
        rig.bridge.run_deferred()

        assert rig.hub.built[0]["provider"] == "edge_tts"
        assert rig.hub.spoken[0][1:3] == ("vi", "vi-VN-HoaiMyNeural")

    def test_no_making_no_name_or_no_collection_is_none(self, rig):
        rig.get("medley", make=False)
        rig.get("[?]")
        rig.bridge.closed = True
        rig.get("medley")

        assert rig.heard == [None, None, None] and rig.bridge.deferred == []
        assert rig.sounds.find("medley") is None


class TestAVoiceOfItsOwn:
    """A note type or card with a voice of its own has that voice's file, not the shared one."""

    _OWN = AIChoice("edge_tts", "", "", "en-GB-HollieNeural")

    def _get(self, rig, own):
        rig.sounds.get("Medley", "en", rig.heard.append, own=own)
        rig.bridge.run_deferred()
        return rig.heard[-1].name

    def test_is_spoken_by_it_and_kept_beside_the_shared_one(self, rig):
        (rig.bridge.media / "_omnia_tts_medley.mp3").write_bytes(b"ID3shared")

        name = self._get(rig, self._OWN)
        assert re.fullmatch(
            r"_omnia_tts_medley@en-gb-hollieneural-[0-9a-f]{6}\.mp3", name
        )
        assert rig.hub.built[-1]["provider"] == "edge_tts"
        assert rig.hub.spoken == [("Medley", None, "en-GB-HollieNeural", 1.0)]
        assert self._get(rig, self._OWN) == name
        assert len(rig.hub.spoken) == 1

    def test_a_model_without_a_voice_is_told_apart_by_its_name(self, rig):
        own = AIChoice("custom:home", "kokoro-82m", "cpu")

        assert self._get(rig, own).startswith("_omnia_tts_medley@kokoro-82m-")

    def test_a_provider_with_its_unnamed_voice_never_takes_the_shared_file(self, rig):
        """Edge and Google name no model, and "(model's own voice)" names no voice."""
        shared = rig.bridge.media / "_omnia_tts_medley.mp3"
        shared.write_bytes(b"ID3shared")
        edge = self._get(rig, AIChoice("edge_tts"))

        assert edge.startswith("_omnia_tts_medley@edge_tts-")
        assert edge != self._get(rig, AIChoice("google_translate"))
        assert shared.read_bytes() == b"ID3shared"

    def test_two_providers_voices_of_one_name_are_two_sounds(self, rig):
        first = self._get(rig, AIChoice("openai", "tts", "", "alloy"))

        assert first != self._get(rig, AIChoice("custom:home", "tts", "", "alloy"))

    def test_where_a_model_runs_changes_nothing(self, rig):
        on_cpu = self._get(
            rig, AIChoice("custom:home", "kokoro-82m", "cpu", "af_heart")
        )

        assert on_cpu == self._get(
            rig, AIChoice("custom:home", "kokoro-82m", "gpu", "af_heart")
        )

    @pytest.mark.parametrize("own", [None, AIChoice()])
    def test_none_of_its_own_is_the_shared_sound(self, rig, own):
        assert self._get(rig, own) == "_omnia_tts_medley.mp3"

    def test_auto_detect_is_the_shared_sound(self, rig):
        rig.hub.auto["en"] = ("edge_tts", "en-US-AriaNeural")
        own = AIChoice("edge_tts", "", "", AUTO_VOICES)

        assert self._get(rig, own) == "_omnia_tts_medley.mp3"
        assert rig.hub.spoken[-1][2] == "en-US-AriaNeural"
