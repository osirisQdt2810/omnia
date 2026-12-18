"""An item spoken once into the media folder, played from it after that."""

from __future__ import annotations

import types

from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.extraction.sound import SoundFallback
from omnia.plugins.reviewing.word_mastery.extraction.sound.speech import ItemSpeech


class _Hub:
    def __init__(self) -> None:
        self.spoken: list[str] = []

    def resolve_auto_voice(self, language):
        return ("edge", f"{language}-voice")

    def tts(self, *, provider="", voice=""):
        hub = self

        class _Tts:
            audio_ext = "mp3"

            def synthesize(self, text, *, lang=None, voice=None):
                hub.spoken.append(text)
                return b"ID3"

        return _Tts()


class TestTheSpokenItem:
    def test_made_once_then_found(self, monkeypatch, tmp_path):
        hub = _Hub()
        written: list[str] = []

        def add(name, data):
            (tmp_path / name).write_bytes(data)
            written.append(name)
            return name

        monkeypatch.setattr(anki_compat, "media_dir", lambda: str(tmp_path))
        monkeypatch.setattr(anki_compat, "add_media_file", add)
        monkeypatch.setattr(
            anki_compat,
            "run_in_background",
            lambda op, on_success, on_failure=None, **_k: on_success(op()),
        )
        speech = ItemSpeech(lambda: hub)
        ready: list[str] = []
        assert speech.cached("rally") == ""
        speech.prepare("rally", ready.append)
        name = SoundFallback.stem("rally", "en") + ".mp3"
        assert written == [name] and ready == [name] and hub.spoken == ["rally"]
        assert speech.cached("rally") == name
        speech.prepare("rally")
        assert hub.spoken == ["rally"]

    def test_played_from_the_media_folder(self, monkeypatch, tmp_path):
        played: list[str] = []
        monkeypatch.setattr(anki_compat, "media_dir", lambda: str(tmp_path))
        monkeypatch.setattr(anki_compat, "replay_audio_file", played.append)
        ItemSpeech(lambda: types.SimpleNamespace()).play("x.mp3")
        assert played == [str(tmp_path / "x.mp3")]
