"""A sound field's voice (``ResolvedVoice.for_rule``): Smart Notes' Sound choice (ADR-034).

A sound field left on "(inherit)" with no voice of its own speaks with the Sound row of the
page's Model section: one provider (Omnia's default when blank), its model and its voice, which
may be Auto-detect. A field that names a voice (Auto-detect among them), or a provider, decides
for itself as it always did.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.presets import AUTO_VOICES, AIChoice
from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule
from omnia.plugins.intelligence.smart_notes.engine import GenerationService
from omnia.plugins.intelligence.smart_notes.engine.generators import (
    TextGenerator,
    TTSGenerator,
)
from omnia.plugins.intelligence.smart_notes.engine.voice import LanguageDetector
from tests.conftest import FakeLLMProvider, FakeTTSProvider


class _RecordingTTS(FakeTTSProvider):
    """Records ``(text, lang, voice)`` for each synthesis."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list = []

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        self.calls.append((text, lang, voice))
        return b"AUDIO"


class _Hub:
    """A ProviderHub stand-in: Smart Notes' Sound choice, and what each call was asked for."""

    def __init__(self, choice: AIChoice) -> None:
        self.choice = choice
        self.voice = _RecordingTTS()
        self.built: list = []
        self.auto: list = []

    def sound_choice(self):
        return self.choice

    def tts(self, *, provider="", voice="", model="", mode=""):
        self.built.append((provider, voice, model, mode))
        return self.voice

    def tts_speed(self):
        return 1.0

    def resolve_auto_voice(self, lang, *, reason=""):
        self.auto.append(lang)
        return ("edge_tts", "vi-VN-HoaiMyNeural")


def _speak(hub: _Hub, **rule) -> None:
    fields = {"Word": "xin chào"}
    rule = SmartNotesFieldRule(
        kind="tts", prompt="{{Word}}", target_field="Audio", **rule
    )
    GenerationService(hub).generate(rule, fields)


class TestASoundFieldOnInherit:
    def test_speaks_with_the_sound_rows_provider_and_model(self):
        hub = _Hub(AIChoice("custom:box", "kokoro-82m", "gpu"))

        _speak(hub)

        assert hub.built == [("custom:box", "", "kokoro-82m", "gpu")]
        assert hub.voice.calls == [("xin chào", None, None)]  # its model's own voice
        assert hub.auto == []  # no language detected, no map read

    def test_its_voice_fixes_the_language_as_a_pinned_one_does(self):
        hub = _Hub(AIChoice("custom:box", "kokoro-82m", "gpu", voice="af_heart"))

        _speak(hub, language="vi")

        assert hub.voice.calls == [("xin chào", None, "af_heart")]

    def test_on_omnias_default_speaks_with_the_default_provider(self):
        hub = _Hub(AIChoice())

        _speak(hub, language="vi")

        assert hub.built == [("", "", "", "")]
        assert hub.voice.calls == [("xin chào", "vi", None)]  # its Language still said

    def test_on_auto_detect_speaks_in_the_voice_its_language_is_mapped_to(self):
        hub = _Hub(AIChoice(voice=AUTO_VOICES))

        _speak(hub, language="vi")

        assert hub.auto == ["vi"]
        assert hub.built == [("edge_tts", "vi-VN-HoaiMyNeural", "", "")]

    def test_auto_detect_under_a_chosen_model_speaks_per_language_too(self):
        # Auto-detect is the choice's voice: each language's mapped voice speaks, never the
        # model's own.
        hub = _Hub(AIChoice("custom:box", "kokoro-82m", "gpu", AUTO_VOICES))

        _speak(hub, language="vi")

        assert hub.auto == ["vi"]
        assert hub.built == [("edge_tts", "vi-VN-HoaiMyNeural", "", "")]
        assert hub.voice.calls == [("xin chào", "vi", "vi-VN-HoaiMyNeural")]


class TestAFieldThatDecidesForItself:
    def test_its_auto_detect_voice_wins_over_the_sound_row(self):
        hub = _Hub(AIChoice("custom:box", "kokoro-82m"))

        _speak(hub, voice=AUTO_VOICES, language="vi")

        assert hub.auto == ["vi"]
        assert hub.built == [("edge_tts", "vi-VN-HoaiMyNeural", "", "")]

    def test_its_auto_detect_voice_is_never_sent_as_a_voice_id(self):
        hub = _Hub(AIChoice())

        _speak(hub, provider="edge_tts", voice=AUTO_VOICES, language="vi")

        assert hub.built == [("edge_tts", "vi-VN-HoaiMyNeural", "", "")]
        assert AUTO_VOICES not in [call[2] for call in hub.voice.calls]

    def test_a_pinned_voice_ignores_the_sound_row(self):
        hub = _Hub(AIChoice("custom:box", "kokoro-82m"))

        _speak(hub, provider="edge_tts", voice="en-GB-RyanNeural")

        assert hub.built == [("edge_tts", "en-GB-RyanNeural", "", "")]

    def test_a_provider_with_no_voice_is_auto_detect_as_before(self):
        hub = _Hub(AIChoice("custom:box", "kokoro-82m"))

        _speak(hub, provider="edge_tts", language="vi")

        assert hub.auto == ["vi"]
        assert hub.built == [("edge_tts", "vi-VN-HoaiMyNeural", "", "")]


class TestOneClipPerItem:
    """``audio_split="items"``: each ``||`` item of the spoken text is a clip of its own."""

    @staticmethod
    def _parts(hub: _Hub, value: str, **rule):
        return GenerationService(hub).generate(
            SmartNotesFieldRule(
                kind="tts",
                prompt="{{Parts}}",
                target_field="Parts audio",
                voice="af_heart",
                **rule,
            ),
            {"Parts": value},
        )

    def test_each_item_is_spoken_on_its_own_in_order_in_one_voice(self):
        hub = _Hub(AIChoice())

        result = self._parts(
            hub,
            "First, <b>we</b> cache it. || || Then the reads drop.",
            audio_split="items",
        )

        assert [call[0] for call in hub.voice.calls] == [
            "First, we cache it.",
            "Then the reads drop.",
        ]
        assert result.clips == (b"AUDIO", b"AUDIO") and result.data == b"AUDIO"
        assert len(hub.built) == 1  # the voice is resolved once

    def test_unset_speaks_the_whole_text_as_one_clip(self):
        hub = _Hub(AIChoice())

        result = self._parts(hub, "One || Two")

        assert [call[0] for call in hub.voice.calls] == ["One || Two"]
        assert result.clips == ()


class TestShortFormsAreSpokenInFull:
    def test_the_voice_gets_the_full_words_and_the_note_keeps_its_own(self):
        hub = _Hub(AIChoice("edge_tts", "", "en-US-JennyNeural"))
        rule = SmartNotesFieldRule(
            target_field="Audio", kind="tts", prompt="{{Word}}", base_field="Word"
        )
        fields = {"Word": "attribute sth to sb"}

        TTSGenerator(hub, LanguageDetector()).generate(rule, fields)

        assert hub.voice.calls[0][0] == "attribute something to someone"
        assert fields == {"Word": "attribute sth to sb"}


class _TalkingLLM(FakeLLMProvider):
    """Thinks aloud ``times`` times, then answers."""

    def __init__(self, times: int) -> None:
        super().__init__()
        self.times = times
        self.asked = 0

    def generate_text(self, prompt, *, system=None, temperature=None, max_tokens=None):
        self.asked += 1
        if self.asked <= self.times:
            return "Please provide the word you would like me to analyze."
        return "a pot for boiling water"


class TestAModelThatThinksAloud:
    def _generate(self, llm):
        hub = SimpleNamespace(llm=lambda **_: llm)
        rule = SmartNotesFieldRule(
            target_field="Def", kind="text", prompt="Define {{Word}}", base_field="Word"
        )
        return TextGenerator(hub).generate(rule, {"Word": "kettle"})

    def test_it_is_asked_once_more(self):
        llm = _TalkingLLM(1)

        assert self._generate(llm).text == "a pot for boiling water"
        assert llm.asked == 2

    def test_the_second_time_is_an_error_and_nothing_is_written(self):
        llm = _TalkingLLM(9)

        with pytest.raises(ProviderError, match="own thinking"):
            self._generate(llm)
        assert llm.asked == 2
