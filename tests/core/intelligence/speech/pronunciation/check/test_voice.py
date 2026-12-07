"""``core/intelligence/speech/pronunciation/check/voice``: a text in the configured voice, once per check (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.speech.pronunciation.check import CheckVoice


class _Tts:
    audio_ext = "mp3"

    def __init__(self, name: str) -> None:
        self.name = name
        self.spoken: list[tuple[str, object, object]] = []

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        self.spoken.append((text, lang, voice))
        return f"{self.name}:{text}".encode()


class _Hub:
    def __init__(self) -> None:
        self.voices: dict[str, _Tts] = {}

    def resolve_auto_voice(self, lang, *, reason=""):
        if lang == "en":
            return "edge_tts", "en-US-AriaNeural"
        raise ProviderError("no voice for " + lang)

    def tts(self, *, provider="", voice=""):
        return self.voices.setdefault(provider, _Tts(provider or "default"))


class TestCheckVoice:
    def test_the_languages_auto_detect_voice_speaks_each_text_once(self):
        hub = _Hub()
        voice = CheckVoice(lambda: hub)
        assert voice.clip("thought", "en") == (b"edge_tts:thought", "mp3")
        voice.clip("thought", "en")
        assert hub.voices["edge_tts"].spoken == [("thought", "en", "en-US-AriaNeural")]

    def test_without_an_auto_detect_voice_the_default_voice_speaks(self):
        hub = _Hub()
        assert CheckVoice(lambda: hub).clip("xin chao", "vi") == (
            b"default:xin chao",
            "mp3",
        )
        assert hub.voices[""].spoken == [("xin chao", "vi", None)]

    def test_a_tts_failure_reaches_the_caller(self):
        class _Broken(_Hub):
            def tts(self, *, provider="", voice=""):
                raise ProviderError("no TTS set up")

        with pytest.raises(ProviderError):
            CheckVoice(_Broken).clip("x", "en")
