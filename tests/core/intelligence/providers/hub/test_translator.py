"""Which provider and model translate: the hub's order (ADR-176), over a fake HTTP client."""

from __future__ import annotations

import pytest

from omnia.core.components.config.models import (
    GeminiLLMSettings,
    LLMSettings,
    OpenAICompatibleLLMSettings,
)
from omnia.core.intelligence.providers import ProviderError, ProviderHub
from omnia.core.intelligence.providers.presets import AIChoice, AIPreset
from omnia.core.intelligence.providers.translate import (
    TRANSLATION_REGISTRY,
    LanguageModelTranslator,
    Translation,
    TranslationProvider,
)
from tests.conftest import FakeHttpClient


class _Config:
    """A repository stand-in: two providers set up, and one plugin's choices."""

    def __init__(self, **choices: AIChoice) -> None:
        self._llm = LLMSettings(
            provider="openai",
            openai=OpenAICompatibleLLMSettings(api_key="k", text_model="gpt-text"),
            gemini=GeminiLLMSettings(api_key="g", text_model="gemini-text"),
        )
        self._choices = choices

    def llm_settings(self) -> LLMSettings:
        return self._llm

    def ai_preset(self, _plugin_id: str) -> AIPreset:
        return AIPreset(self._choices)


class _Recorder:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def record(self, **row) -> None:
        self.rows.append(row)


def _hub(http: FakeHttpClient | None = None, **choices: AIChoice) -> ProviderHub:
    return ProviderHub(
        http=http or FakeHttpClient(), config=_Config(**choices)
    ).for_plugin("translate")


@pytest.fixture
def service(monkeypatch) -> type[TranslationProvider]:
    """A translation service registered for one test, as DeepL would be."""

    class _Service(TranslationProvider):
        name = "deep_words"

        def __init__(self, config: dict) -> None:
            self.config = config

        @classmethod
        def from_config(cls, config, http=None):
            return cls(config)

        def translate(self, text, target, source="", *, instructions=""):
            return Translation(f"[{target}] {text}")

    monkeypatch.setitem(TRANSLATION_REGISTRY._classes, "deep_words", _Service)
    return _Service


class TestWhatTranslates:
    def test_nothing_chosen_is_omnias_default_text_model(self):
        translator = _hub().translator()

        assert isinstance(translator, LanguageModelTranslator)
        assert translator.model == "gpt-text"
        assert translator._llm.name == "openai_compatible"

    def test_the_features_text_choice_is_never_its_translation_choice(self):
        translator = _hub(text=AIChoice("gemini", "flash")).translator()

        assert translator.model == "gpt-text"

    def test_the_features_choice_comes_before_the_default(self):
        translator = _hub(translate=AIChoice("gemini", "flash")).translator()

        assert (translator._llm.name, translator.model) == ("gemini", "flash")

    def test_a_provider_chosen_alone_uses_its_own_model(self):
        translator = _hub(translate=AIChoice("gemini")).translator()

        assert translator.model == "gemini-text"

    def test_a_callers_pin_wins_as_a_pair(self):
        hub = _hub(translate=AIChoice("gemini", "flash"))

        translator = hub.translator(provider="openai")

        assert translator.model == "gpt-text"

    def test_a_registered_service_is_built_as_one(self, service):
        translator = _hub(translate=AIChoice("deep_words", "pro")).translator()

        assert isinstance(translator, service)
        assert translator.config == {"provider": "deep_words", "model": "pro"}
        assert translator.translate("Hi", "Vietnamese").text == "[Vietnamese] Hi"

    def test_an_unknown_provider_is_refused(self):
        with pytest.raises(ProviderError):
            _hub(translate=AIChoice("gone", "x")).translator()


class TestTheCall:
    def test_it_is_one_text_call_and_is_recorded_like_one(self):
        http = FakeHttpClient(json={"choices": [{"message": {"content": "Xin chào"}}]})
        recorder = _Recorder()
        hub = ProviderHub(http=http, config=_Config(), recorder=recorder)

        translated = hub.for_plugin("translate").translator().translate("Hi", "French")

        assert translated.text == "Xin chào"
        assert len(http.calls) == 1
        payload = http.calls[0][2]
        assert payload["model"] == "gpt-text" and payload["temperature"] == 0.2
        assert [message["role"] for message in payload["messages"]] == [
            "system",
            "user",
        ]
        assert len(recorder.rows) == 1
