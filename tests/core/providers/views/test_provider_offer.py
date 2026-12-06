"""Which shipped providers a picker offers: the ones that can be set up from here."""

from __future__ import annotations

from omnia.core.config.models import LLMSettings, STTSettings, TTSSettings
from omnia.core.providers.llm.registry import LLM_REGISTRY
from omnia.core.providers.stt import STT_REGISTRY
from omnia.core.providers.tts.registry import TTS_REGISTRY
from omnia.core.providers.views import ProviderOffer


def _offer(**overrides) -> ProviderOffer:
    return ProviderOffer(
        overrides.get("llm", LLMSettings()),
        overrides.get("tts", TTSSettings()),
        overrides.get("stt", STTSettings()),
    )


class TestAFreshProfile:
    def test_language_models_are_the_ones_keys_has_a_card_for(self):
        offered = set(_offer().registry("text", LLM_REGISTRY))

        assert offered == {"gemini", "gemini_vertex", "openrouter"}

    def test_speech_recognition_is_the_local_engine_only(self):
        assert list(_offer().registry("stt", STT_REGISTRY)) == ["faster_whisper"]

    def test_voices_are_the_keyless_ones_and_google_cloud(self):
        offered = set(_offer().registry("tts", TTS_REGISTRY))

        assert offered == {
            "edge_tts",
            "google_translate",
            "piper",
            "kokoro",
            "viettts",
            "google_cloud",
        }

    def test_an_endpoint_is_always_offered(self):
        offer = _offer()

        for kind in ("text", "image", "stt", "tts"):
            assert offer.offers(kind, "custom:gpu")


class TestAKeyWrittenByHand:
    def test_puts_its_provider_back_in_the_list(self):
        offer = _offer(
            llm=LLMSettings.parse_obj({"openai": {"api_key": "k"}}),
            stt=STTSettings.parse_obj({"openai_compatible": {"api_key": "k"}}),
            tts=TTSSettings.parse_obj({"openrouter": {"api_key": "k"}}),
        )

        assert offer.offers("text", "openai")
        assert offer.offers("stt", "openai_compatible")
        assert offer.offers("tts", "openrouter")

    def test_the_retired_slot_is_never_offered(self):
        llm = LLMSettings.parse_obj({"openai_compatible": {"base_url": "http://h/v1"}})

        assert not _offer(llm=llm).offers("text", "openai_compatible")


class TestNames:
    def test_keeps_the_offered_ones_in_their_order(self):
        names = ["openai", "faster_whisper", "openai_compatible", "custom:a"]

        assert _offer().names("stt", names) == ["faster_whisper", "custom:a"]

    def test_without_speech_settings_every_engine_is_offered(self):
        offer = ProviderOffer(LLMSettings())

        assert offer.offers("stt", "openai")
