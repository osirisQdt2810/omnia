"""Which shipped providers a picker offers: the ones that can be set up from here."""

from __future__ import annotations

from omnia.core.components.config.models import LLMSettings, STTSettings, TTSSettings
from omnia.core.intelligence.providers.hub.views import ProviderOffer
from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY
from omnia.core.intelligence.providers.stt import STT_REGISTRY
from omnia.core.intelligence.providers.translate import (
    TRANSLATION_REGISTRY,
    TranslationProvider,
)
from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY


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

    def test_translation_offers_what_text_does_and_every_translation_service(
        self, monkeypatch
    ):
        class _Service(TranslationProvider):
            def translate(self, text, target, source="", *, instructions=""):
                raise NotImplementedError

        assert set(_offer().registry("translate", LLM_REGISTRY)) == set(
            _offer().registry("text", LLM_REGISTRY)
        )
        monkeypatch.setitem(TRANSLATION_REGISTRY._classes, "deep_words", _Service)
        assert list(_offer().registry("translate", TRANSLATION_REGISTRY)) == [
            "deep_words"
        ]

    def test_speech_recognition_offers_nothing_until_a_key_is_set(self):
        # Every speech-to-text engine moved into omnia-infer (ADR-071) or needs a cloud key
        # (D5): nothing is offered until the learner sets one, or adds an endpoint.
        assert list(_offer().registry("stt", STT_REGISTRY)) == []

    def test_voices_are_the_keyless_ones_and_google_cloud(self):
        offered = set(_offer().registry("tts", TTS_REGISTRY))

        assert offered == {"edge_tts", "google_translate", "google_cloud"}

    def test_an_endpoint_is_always_offered(self):
        offer = _offer()

        for kind in ("text", "image", "stt", "tts", "translate"):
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
        names = ["openai", "custom:a", "openai_compatible"]

        assert _offer().names("stt", names) == ["custom:a"]

    def test_without_speech_settings_every_engine_is_offered(self):
        offer = ProviderOffer(LLMSettings())

        assert offer.offers("stt", "openai")
