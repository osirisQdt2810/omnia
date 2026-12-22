"""The prompt and the items' sounds, found or made: the prompt made once per wording and kept
under ``user_files``; an item's sound played when it is in the media folder, else made and
written under exactly its name when the card makes missing sounds, else skipped (TODO 58).

The provider hub is faked; background work runs inline unless the bridge defers it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.presets import AUTO_VOICES, AIChoice
from omnia.plugins.reviewing.voice_answer.listening.items_aloud import AloudClips
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeBridge


class _TTS:
    def __init__(self, hub: _Hub, ext: str) -> None:
        self._hub = hub
        self.audio_ext = ext

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0) -> bytes:
        if self._hub.fail:
            raise ProviderError("offline")
        self._hub.spoken.append((text, lang, voice, speed))
        return b"ID3" + text.encode()


class _Hub:
    """Voice Answer's provider hub: its sound choice, the Auto-detect voices, a TTS."""

    def __init__(self, choice: AIChoice | None = None, *, ext: str = "mp3") -> None:
        self.choice = choice or AIChoice()
        self.ext = ext
        self.auto: dict[str, tuple[str, str]] = {}
        self.fail = False
        self.built: list[dict] = []
        self.spoken: list[tuple] = []

    def sound_choice(self) -> AIChoice:
        return self.choice

    def resolve_auto_voice(self, lang: str) -> tuple[str, str]:
        if lang not in self.auto:
            raise ProviderError(f"no voice for {lang}")
        return self.auto[lang]

    def tts(self, **pin) -> _TTS:
        self.built.append(pin)
        return _TTS(self, self.ext)

    def tts_speed(self) -> float:
        return 1.0


class _Rig:
    def __init__(self, tmp_path: Path, hub: _Hub | None = None) -> None:
        self.hub = hub or _Hub()
        self.bridge = FakeBridge(side="answer")
        self.bridge.media = tmp_path / "collection.media"
        self.bridge.media.mkdir()
        self.user_files = tmp_path / "user_files"
        self.clips = AloudClips(lambda: self.hub, self.bridge, self.user_files)
        self.heard: list = []

    def prompt(self, words: str) -> None:
        self.clips.prompt(words, self.heard.append)

    def item(self, item: str, *, make: bool = True, language: str = "en") -> None:
        self.clips.item(item, language, make, self.heard.append)


@pytest.fixture
def rig(tmp_path) -> _Rig:
    return _Rig(tmp_path)


class TestThePrompt:
    def test_it_is_made_once_at_a_tenth_faster_in_english_and_kept(self, rig):
        rig.prompt("Say a synonym to move on")
        rig.prompt("Say a synonym to move on")

        assert rig.hub.spoken == [("Say a synonym to move on", "en", None, 1.1)]
        first, second = rig.heard
        assert first == second and first.read_bytes() == b"ID3Say a synonym to move on"
        # Under the add-on's own files, never the collection's media.
        assert first.parent == rig.user_files / "voice_answer"
        assert first.name.startswith("prompt-") and first.suffix == ".mp3"
        assert list(rig.bridge.media.iterdir()) == []

    def test_another_wording_is_another_clip(self, rig):
        rig.prompt("Say a synonym to move on")
        rig.prompt("Say a synonym, or done, to move on")

        assert len(rig.hub.spoken) == 2 and rig.heard[0] != rig.heard[1]

    def test_a_chosen_voice_speaks_it(self, tmp_path):
        hub = _Hub(AIChoice("edge_tts", voice="en-US-AriaNeural"))
        rig = _Rig(tmp_path, hub)

        rig.prompt("Say a synonym to move on")

        assert hub.built[-1]["provider"] == "edge_tts"
        # A chosen voice fixes the language.
        assert hub.spoken == [
            ("Say a synonym to move on", None, "en-US-AriaNeural", 1.1)
        ]

    def test_auto_detect_speaks_it_in_the_english_voice(self, tmp_path):
        hub = _Hub(AIChoice(voice=AUTO_VOICES))
        hub.auto["en"] = ("edge_tts", "en-GB-SoniaNeural")
        rig = _Rig(tmp_path, hub)

        rig.prompt("Say a synonym to move on")

        assert hub.spoken[0][1:3] == ("en", "en-GB-SoniaNeural")

    def test_a_wav_voice_keeps_its_extension(self, tmp_path):
        rig = _Rig(tmp_path, _Hub(ext="wav"))

        rig.prompt("Say a synonym to move on")

        assert rig.heard[0].suffix == ".wav"

    def test_a_failure_is_none_and_is_tried_again_next_time(self, rig):
        rig.hub.fail = True
        rig.prompt("Say a synonym to move on")
        rig.hub.fail = False
        rig.prompt("Say a synonym to move on")

        assert rig.heard[0] is None and rig.heard[1].is_file()

    def test_asked_again_while_it_is_made_it_waits_for_that_one(self, rig):
        rig.bridge.defer = True
        rig.prompt("Say a synonym to move on")
        rig.prompt("Say a synonym to move on")
        assert rig.heard == [] and len(rig.bridge.deferred) == 1

        rig.bridge.run_deferred()

        assert len(rig.hub.spoken) == 1
        assert rig.heard[0] == rig.heard[1] and rig.heard[0].is_file()


class TestAnItemsSound:
    def test_an_existing_file_is_played_and_nothing_is_made(self, rig):
        kept = rig.bridge.media / "_omnia_tts_courageous.mp3"
        kept.write_bytes(b"ID3mine")

        rig.item("Courageous")

        assert rig.heard == [kept] and rig.hub.spoken == []

    def test_a_missing_one_is_made_written_under_its_name_and_played(self, rig):
        rig.item("Dũng cảm", language="vi")

        made = rig.bridge.media / "_omnia_tts_dũng_cảm.mp3"
        assert rig.heard == [made] and made.read_bytes() == "ID3Dũng cảm".encode()
        assert rig.bridge.written == ["_omnia_tts_dũng_cảm.mp3"]
        # Spoken as the note lists it, in the item's language, at the voices' own pace.
        assert rig.hub.spoken == [("Dũng cảm", "vi", None, 1.0)]

    def test_a_missing_one_without_making_sounds_is_skipped(self, rig):
        rig.item("courageous", make=False)

        assert rig.heard == [None]
        assert rig.hub.spoken == [] and rig.bridge.written == []

    def test_a_failed_one_is_skipped(self, rig):
        rig.hub.fail = True

        rig.item("courageous")

        assert rig.heard == [None] and rig.bridge.written == []

    def test_without_a_language_it_is_spoken_in_english(self, tmp_path):
        hub = _Hub(AIChoice(voice=AUTO_VOICES))
        hub.auto["en"] = ("edge_tts", "en-US-AriaNeural")
        rig = _Rig(tmp_path, hub)

        rig.item("courageous", language="")

        assert hub.spoken[0][1:3] == ("en", "en-US-AriaNeural")

    def test_an_item_with_no_name_or_no_collection_is_skipped(self, rig):
        rig.item("[?]")
        rig.bridge.media = None
        rig.item("courageous")

        assert rig.heard == [None, None] and rig.hub.spoken == []

    def test_a_write_that_fails_is_skipped(self, rig):
        rig.bridge.defer = True
        rig.item("courageous")
        rig.bridge.media = None  # the collection closed while it was spoken

        rig.bridge.run_deferred()

        assert rig.heard == [None]
