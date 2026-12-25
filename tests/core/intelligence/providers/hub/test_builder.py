"""ProviderHub: the nested-config → flat-factory projection and the google_cloud auth bridge.

These guard the central design decisions of the per-provider config refactor: the hub (not
the factory) flattens the active ``[llm.<provider>]`` subsection (mapping ``text_model`` →
``model``), bridges the Google auth from ``[llm.gemini_vertex]`` into google_cloud TTS, and
defers an unknown provider to the factory's clear error (so config load never bricks).
"""

from __future__ import annotations

import json

import pytest

from omnia.core.components.config.models import (
    GeminiLLMSettings,
    GeminiVertexLLMSettings,
    LLMSettings,
    OpenAICompatibleLLMSettings,
    STTSettings,
    TTSSettings,
)
from omnia.core.intelligence.providers import (
    ProviderCache,
    ProviderError,
    ProviderHub,
    split_provider_voice,
)
from omnia.core.intelligence.providers.presets import AUTO_VOICES, AIChoice, AIPreset
from tests.conftest import FakeHttpClient


class TestProviderHub:
    def test_llm_config_projects_active_subsection_and_maps_text_model(self):
        settings = LLMSettings(
            provider="openrouter",
            openrouter=OpenAICompatibleLLMSettings(
                api_key="k", base_url="https://o/api/v1", text_model="x/y"
            ),
        )
        config = ProviderHub(settings)._configs.llm_config()
        assert config["provider"] == "openrouter"
        assert config["model"] == "x/y"  # text_model -> model
        assert "text_model" not in config  # mapped away, not duplicated
        assert config["api_key"] == "k"
        assert config["base_url"] == "https://o/api/v1"

    def test_llm_config_unknown_provider_defers_to_factory_error(self):
        # active() returns None for an unknown provider, so the config is just
        # {"provider": ...} and the factory raises the clear "unknown provider" error
        # LAZILY (config load never fails).
        settings = LLMSettings(provider="openai")
        settings.provider = "nope"  # the field accepts any str by design
        config = ProviderHub(settings)._configs.llm_config()
        assert config == {"provider": "nope"}
        with pytest.raises(ProviderError):
            ProviderHub(settings).llm()

    def test_tts_google_cloud_merges_vertex_auth(self):
        llm = LLMSettings(
            gemini_vertex=GeminiVertexLLMSettings(project="proj", access_token="tok")
        )
        http = FakeHttpClient(json={"audioContent": "QUJD"})  # base64("ABC")
        provider = ProviderHub(
            llm, TTSSettings(provider="google_cloud"), http=http
        ).tts()
        audio = provider.synthesize("hi", lang="en")
        assert audio == b"ABC"
        # The synthesize call carried the bridged Vertex bearer token.
        _, url, _payload, headers = http.calls[0]
        assert "texttospeech.googleapis.com" in url
        assert headers["Authorization"] == "Bearer tok"

    def test_tts_non_google_cloud_does_not_merge_vertex_auth(self):
        llm = LLMSettings(
            gemini_vertex=GeminiVertexLLMSettings(project="proj", access_token="tok")
        )
        # google_translate is keyless; the hub must not inject Vertex auth into config.
        config = ProviderHub(llm, TTSSettings(provider="google_translate"))
        built = config.tts()
        assert built.name == "google_translate"

    def test_llm_no_override_builds_the_active_provider(self):
        settings = LLMSettings(
            provider="openai",
            openai=OpenAICompatibleLLMSettings(api_key="k", text_model="active-model"),
        )
        provider = ProviderHub(settings, http=FakeHttpClient()).llm()
        assert provider.name == "openai_compatible"
        # The model is fixed at construction from the active subsection's text_model.
        assert provider._model == "active-model"

    def test_llm_model_override_builds_a_provider_pinned_to_that_model(self):
        # A per-rule model override yields a provider INSTANCE configured with it (the model is
        # never threaded into generate_text) — same provider, different fixed model.
        settings = LLMSettings(
            provider="openai",
            openai=OpenAICompatibleLLMSettings(api_key="k", text_model="active-model"),
        )
        hub = ProviderHub(settings, http=FakeHttpClient())
        provider = hub.llm(model="rule-model")
        assert provider.name == "openai_compatible"
        assert provider._model == "rule-model"

    def test_llm_image_model_override_pins_image_model_not_text_model(self):
        # An image rule pins image_model (so generate_image targets it); the configured text
        # model is left intact — the two are distinct fields on the same provider.
        settings = LLMSettings(
            provider="gemini",
            gemini=GeminiLLMSettings(api_key="g", text_model="active-text"),
        )
        hub = ProviderHub(settings, http=FakeHttpClient())
        provider = hub.llm(image_model="img-model")
        assert provider.name == "gemini"
        assert provider._image_model == "img-model"
        assert provider._model == "active-text"  # text model not clobbered

    def test_llm_provider_override_switches_provider_and_keeps_its_creds(self):
        settings = LLMSettings(
            provider="openai",
            openai=OpenAICompatibleLLMSettings(api_key="k"),
            gemini=GeminiLLMSettings(api_key="g-key", text_model="gemini-x"),
        )
        provider = ProviderHub(settings, http=FakeHttpClient()).llm(provider="gemini")
        assert provider.name == "gemini"
        assert provider._model == "gemini-x"

    def test_llm_override_is_cached_by_provider_and_model(self):
        settings = LLMSettings(
            provider="openai", openai=OpenAICompatibleLLMSettings(api_key="k")
        )
        hub = ProviderHub(settings, http=FakeHttpClient())
        first = hub.llm(model="m1")
        again = hub.llm(model="m1")
        other = hub.llm(model="m2")
        assert first is again  # same (provider, model) reuses the instance
        assert first is not other

    def test_the_unpinned_call_is_cached_too(self):
        """The DEFAULT path — a rule pinning neither provider nor model — must not rebuild.

        Building a provider is not always free: gemini_vertex resolves a service-account token
        source whose token cache starts EMPTY, so a rebuild means a fresh RS256 JWT sign and an
        OAuth round trip. Uncached, that happened once per field of every note — and it
        happened while the hub's cache lock was held, serialising every concurrent worker
        behind one network call.
        """
        settings = LLMSettings(
            provider="openai", openai=OpenAICompatibleLLMSettings(api_key="k")
        )
        hub = ProviderHub(settings, http=FakeHttpClient())

        assert hub.llm() is hub.llm()

    def test_the_unpinned_call_shares_the_entry_with_an_explicit_pin(self):
        # Both resolve to the same provider with the same model, so they must be one instance —
        # otherwise "cached by (provider, model)" quietly means two.
        settings = LLMSettings(
            provider="openai", openai=OpenAICompatibleLLMSettings(api_key="k")
        )
        hub = ProviderHub(settings, http=FakeHttpClient())

        assert hub.llm() is hub.llm(provider="openai")

    def test_a_hub_with_no_settings_still_caches(self):
        hub = ProviderHub(http=FakeHttpClient())

        with pytest.raises(ProviderError):
            hub.llm()  # no provider configured — the factory's clear error, not a crash

    def test_tts_named_provider_builds_that_provider(self):
        # tts(provider="edge_tts") builds edge_tts even though the active provider is something
        # else (an Auto-detect voice's provider, or a per-field override).
        settings = TTSSettings(provider="google_translate")
        provider = ProviderHub(None, settings, http=FakeHttpClient()).tts(
            provider="edge_tts"
        )
        assert provider.name == "edge_tts"

    def test_tts_no_override_builds_the_active_provider(self):
        settings = TTSSettings(provider="edge_tts")
        provider = ProviderHub(None, settings, http=FakeHttpClient()).tts()
        assert provider.name == "edge_tts"

    def test_tts_is_cached_by_provider(self):
        """The TTS twin of the LLM cache, and for the same measured reason.

        ``tts()`` is called once per audio FIELD of every note, and a google_cloud rebuild mints
        a fresh service-account token source with an empty cache — an RS256 sign in pure Python
        (GIL-bound, so N workers serialise on it) plus an OAuth round trip, per synthesis. The
        LLM path fixed exactly this; the TTS sibling was left uncached.
        """
        hub = ProviderHub(None, TTSSettings(provider="edge_tts"), http=FakeHttpClient())

        assert hub.tts() is hub.tts()
        assert hub.tts() is hub.tts(provider="edge_tts")  # unpinned shares the entry
        assert hub.tts(provider="google_translate") is not hub.tts()

    def test_a_tts_config_reload_drops_the_cached_provider(self):
        """A live voice/credential edit must be picked up without an Anki restart."""

        class _Repo:
            def __init__(self) -> None:
                self.tts = TTSSettings(provider="edge_tts")

            def llm_settings(self):
                return None

            def tts_settings(self):
                return self.tts

        repo = _Repo()
        hub = ProviderHub(http=FakeHttpClient(), config=repo)
        first = hub.tts()

        repo.tts = TTSSettings(provider="edge_tts")  # a reload yields a NEW object

        assert hub.tts() is not first

    def test_resolve_auto_voice_splits_the_mapping(self):
        settings = TTSSettings(
            provider="edge_tts",
            auto_voices={"ja": "edge_tts:ja-JP-NanamiNeural"},
        )
        hub = ProviderHub(None, settings)
        assert hub.resolve_auto_voice("ja") == ("edge_tts", "ja-JP-NanamiNeural")

    def test_resolve_auto_voice_allows_empty_voice_for_language_only_provider(self):
        # "google_translate:" maps to (provider, "") — the provider speaks the language directly.
        settings = TTSSettings(
            provider="google_translate",
            auto_voices={"th": "google_translate:"},
        )
        hub = ProviderHub(None, settings)
        assert hub.resolve_auto_voice("th") == ("google_translate", "")

    def test_resolve_auto_voice_raises_clear_error_when_unmapped(self):
        hub = ProviderHub(None, TTSSettings(provider="edge_tts"))
        with pytest.raises(ProviderError) as exc:
            hub.resolve_auto_voice("ja")
        assert "Auto-detect voice" in str(exc.value) and "'ja'" in str(exc.value)

    def test_vertex_auth_only_exposes_auth_fields_not_model_ids(self):
        llm = LLMSettings(
            gemini_vertex=GeminiVertexLLMSettings(
                project="proj", access_token="tok", text_model="m", image_model="i"
            )
        )
        auth = ProviderHub(llm)._configs.vertex_auth()
        assert auth["project"] == "proj"
        assert auth["access_token"] == "tok"
        # model ids are NOT auth — they must not leak into the TTS auth bridge
        assert "text_model" not in auth and "image_model" not in auth


class TestProviderCache:
    """One cache behind a hub and every view of it: a provider is built once, wherever asked."""

    def test_two_hubs_sharing_a_cache_return_the_same_instance(self):
        settings = LLMSettings(
            provider="openai", openai=OpenAICompatibleLLMSettings(api_key="k")
        )
        cache = ProviderCache()
        first = ProviderHub(settings, http=FakeHttpClient(), cache=cache)
        second = ProviderHub(settings, http=FakeHttpClient(), cache=cache)

        assert first.llm(model="m") is second.llm(model="m")
        assert ProviderHub(settings, http=FakeHttpClient()).llm(model="m") is not (
            first.llm(model="m")
        )

    def test_it_builds_once_per_key(self):
        cache, built = ProviderCache(), []
        settings = object()

        def build() -> object:
            built.append(1)
            return object()

        one = cache.get_or_build("llm", settings, ("p", "m", ""), build)

        assert cache.get_or_build("llm", settings, ("p", "m", ""), build) is one
        assert len(built) == 1

    def test_new_settings_drop_only_that_kinds_entries(self):
        # A voice edit must not throw away LLM providers whose token sources are still warm.
        cache = ProviderCache()
        llm_settings, tts_settings = object(), object()
        text = cache.get_or_build("llm", llm_settings, "p", object)
        voice = cache.get_or_build("tts", tts_settings, "edge_tts", object)

        assert cache.get_or_build("tts", object(), "edge_tts", object) is not voice
        assert cache.get_or_build("llm", llm_settings, "p", object) is text


class _PresetConfig:
    """A repository stand-in: the provider settings plus each plugin's AI preset."""

    def __init__(
        self,
        presets: dict | None = None,
        auto_voices: dict | None = None,
        auto_detect_voice: bool = False,
    ) -> None:
        self.auto_voices = auto_voices or {}
        self.auto_detect_voice = auto_detect_voice
        self.llm = LLMSettings(
            provider="openai",
            openai=OpenAICompatibleLLMSettings(
                api_key="k", text_model="gpt-text", image_model="gpt-image"
            ),
            gemini=GeminiLLMSettings(
                api_key="g", text_model="gemini-text", image_model="gemini-image"
            ),
        )
        self.presets = presets or {}

    def llm_settings(self) -> LLMSettings:
        return self.llm

    def tts_settings(self) -> TTSSettings:
        return TTSSettings(
            auto_voices=self.auto_voices, auto_detect_voice=self.auto_detect_voice
        )

    def stt_settings(self) -> STTSettings:
        return STTSettings()

    def ai_preset(self, plugin_id: str) -> AIPreset:
        return AIPreset(self.presets.get(plugin_id, {}))

    def raw_section(self, section: str) -> dict:
        """No raw provider table of its own: a legacy translation then finds nothing."""
        return {}


class TestTheSoundChoice:
    """What a sound left to a plugin speaks with: its ``tts`` choice (ADR-034)."""

    @staticmethod
    def _view(
        choice: AIChoice,
        auto_voices: dict | None = None,
        auto_detect_voice: bool = False,
    ) -> ProviderHub:
        config = _PresetConfig(
            {"notes": {"tts": choice}}, auto_voices, auto_detect_voice
        )
        return ProviderHub(http=FakeHttpClient(), config=config).for_plugin("notes")

    def test_its_choice_is_one_provider_and_its_model(self):
        choice = AIChoice("custom:box", "kokoro-82m", "gpu")

        assert self._view(choice).sound_choice() == choice

    def test_auto_detect_holds_while_a_language_has_a_voice(self):
        view = self._view(
            AIChoice(voice=AUTO_VOICES), {"en": "edge_tts:en-GB-RyanNeural"}
        )

        assert view.sound_choice() == AIChoice(voice=AUTO_VOICES)

    def test_auto_detect_with_no_voice_mapped_is_omnias_default(self):
        # As the Model section shows it: Auto-detect is only offered once it is set up.
        view = self._view(AIChoice(voice=AUTO_VOICES), {"en": ":no-provider"})

        assert view.sound_choice() == AIChoice()

    def test_auto_detect_is_a_voice_under_any_provider_and_model(self):
        choice = AIChoice("custom:box", "kokoro-82m", "gpu", AUTO_VOICES)

        view = self._view(choice, {"en": "edge_tts:en-GB-RyanNeural"})

        assert view.sound_choice() == choice

    def test_with_no_voice_mapped_its_model_speaks_in_its_own_voice(self):
        choice = AIChoice("custom:box", "kokoro-82m", "gpu", AUTO_VOICES)

        sound = self._view(choice).sound_choice()

        assert sound == AIChoice("custom:box", "kokoro-82m", "gpu")

    def test_omnias_default_voice_on_auto_detect_reaches_a_choice_left_to_it(self):
        mapped = {"en": "edge_tts:en-GB-RyanNeural"}

        left = self._view(AIChoice(), mapped, auto_detect_voice=True)
        own = self._view(AIChoice("edge_tts"), mapped, auto_detect_voice=True)

        assert left.sound_choice() == AIChoice(voice=AUTO_VOICES)
        assert own.sound_choice() == AIChoice("edge_tts")

    def test_an_unscoped_hub_speaks_omnias_default(self):
        config = _PresetConfig({"notes": {"tts": AIChoice("edge_tts")}})

        assert ProviderHub(config=config).sound_choice() == AIChoice()

    def test_an_endpoints_model_and_mode_build_an_instance_of_their_own(
        self, config_repo
    ):
        config_repo.add_custom_provider("llm", "box")
        hub = ProviderHub(http=FakeHttpClient(), config=config_repo)

        chosen = hub.tts(provider="custom:box", model="kokoro-82m", mode="gpu")
        config = chosen._wrapped._config

        assert (config["model"], config["mode"]) == ("kokoro-82m", "gpu")
        assert hub.tts(provider="custom:box") is not chosen
        assert hub.tts(provider="custom:box", model="kokoro-82m", mode="gpu") is chosen


class TestPerPluginViews:
    """A plugin's hub asks for its own choice when a call pins nothing (ADR-034)."""

    @staticmethod
    def _hub(presets: dict | None = None) -> ProviderHub:
        return ProviderHub(http=FakeHttpClient(), config=_PresetConfig(presets))

    def test_an_unscoped_hub_never_reads_a_preset(self):
        hub = self._hub({"checker": {"text": AIChoice("gemini", "flash")}})

        assert hub.llm().name == "openai_compatible"
        assert hub.preset_choice("text") == AIChoice()

    def test_a_plugins_view_follows_its_text_choice(self):
        view = self._hub({"checker": {"text": AIChoice("gemini", "flash")}}).for_plugin(
            "checker"
        )

        provider = view.llm()

        assert provider.name == "gemini"
        assert provider._model == "flash"
        assert view.preset_choice("text") == AIChoice("gemini", "flash")

    def test_a_pin_wins_as_a_pair(self):
        # A field pinned to openai keeps openai's own model, never the preset's gemini one.
        view = self._hub({"checker": {"text": AIChoice("gemini", "flash")}}).for_plugin(
            "checker"
        )

        provider = view.llm(provider="openai")

        assert provider.name == "openai_compatible"
        assert provider._model == "gpt-text"

    def test_a_view_shares_the_hubs_cache(self):
        hub = self._hub({"checker": {"text": AIChoice("gemini", "flash")}})

        assert hub.for_plugin("checker").llm() is hub.llm(
            provider="gemini", model="flash"
        )

    def test_another_plugin_without_a_choice_gets_omnias_default(self):
        hub = self._hub({"checker": {"text": AIChoice("gemini", "flash")}})

        assert hub.for_plugin("other").llm() is hub.llm()

    def test_an_image_follows_the_image_choice_never_the_text_one(self):
        text_only = self._hub({"checker": {"text": AIChoice("gemini", "flash")}})
        image = self._hub({"checker": {"image": AIChoice("gemini", "imagen")}})

        unpinned = text_only.for_plugin("checker").image_llm()
        chosen = image.for_plugin("checker").image_llm()

        assert (unpinned.name, unpinned._image_model) == (
            "openai_compatible",
            "gpt-image",
        )
        assert (chosen.name, chosen._image_model) == ("gemini", "imagen")

    def test_an_image_asked_of_llm_follows_the_image_choice(self):
        # However an image is asked for, the text choice never answers it.
        view = self._hub(
            {
                "checker": {
                    "text": AIChoice("openai", "gpt-text"),
                    "image": AIChoice("gemini", "imagen"),
                }
            }
        ).for_plugin("checker")

        unpinned = view.llm(image_model="")
        pinned = view.llm(image_model="gpt-image", provider="openai")

        assert (unpinned.name, unpinned._image_model) == ("gemini", "imagen")
        assert unpinned is view.image_llm()
        assert (pinned.name, pinned._image_model) == ("openai_compatible", "gpt-image")

    def test_an_image_pin_wins_as_a_pair(self):
        view = self._hub(
            {"checker": {"image": AIChoice("gemini", "imagen")}}
        ).for_plugin("checker")

        provider = view.image_llm(provider="openai")

        assert (provider.name, provider._image_model) == (
            "openai_compatible",
            "gpt-image",
        )

    def test_speech_to_text_with_nothing_chosen_says_where_to_choose(self):
        # A fresh profile's [stt].provider is "" (D5): never the registry's developer string.
        with pytest.raises(ProviderError, match="AI settings → Speech") as caught:
            self._hub().stt()
        assert "Unknown" not in str(caught.value)

    def test_speech_to_text_follows_its_choice_through_legacy_translation(self):
        """``faster_whisper`` (deleted, §5.1) is translated by the hub before it ever reaches
        the registry (ADR-071); with no local omnia-infer endpoint to point at (D2), both the
        preset's choice and an explicit pin raise the three-step message rather than building
        an unknown provider."""
        view = self._hub(
            {"checker": {"stt": AIChoice("faster_whisper", "tiny.en")}}
        ).for_plugin("checker")

        with pytest.raises(ProviderError, match="omnia-infer"):
            view.stt()
        with pytest.raises(ProviderError, match="omnia-infer"):
            view.stt(provider="faster_whisper")

    def test_an_edit_applies_to_the_next_call(self):
        config = _PresetConfig()
        view = ProviderHub(http=FakeHttpClient(), config=config).for_plugin("checker")
        assert view.llm().name == "openai_compatible"

        config.presets = {"checker": {"text": AIChoice("gemini", "")}}

        assert view.llm().name == "gemini"

    def test_a_config_that_keeps_no_presets_follows_the_default(self):
        class _Plain:
            def llm_settings(self):
                return _PresetConfig().llm

            def tts_settings(self):
                return TTSSettings()

        view = ProviderHub(http=FakeHttpClient(), config=_Plain()).for_plugin("checker")

        assert view.llm().name == "openai_compatible"
        assert view.preset_choice("text") == AIChoice()


class TestSplitProviderVoice:
    def test_splits_on_the_first_colon(self):
        assert split_provider_voice("edge_tts:ja-JP-NanamiNeural") == (
            "edge_tts",
            "ja-JP-NanamiNeural",
        )

    def test_keeps_a_voice_id_that_itself_has_a_colon(self):
        assert split_provider_voice("p:a:b") == ("p", "a:b")

    def test_empty_voice_after_colon(self):
        assert split_provider_voice("google_translate:") == ("google_translate", "")

    def test_no_colon_yields_empty_voice(self):
        assert split_provider_voice("edge_tts") == ("edge_tts", "")

    def test_blank_value(self):
        assert split_provider_voice("") == ("", "")


def _answer(method, url, payload, headers):
    """Any OpenAI-shaped answer: a chat reply, or a transcript."""
    if "transcriptions" in url:
        return {"text": "hi"}
    return {"choices": [{"message": {"content": "ok"}}]}


class TestTheModeHeader:
    """Where an endpoint runs a model travels in ``X-Omnia-Mode`` on every request (0.8)."""

    @staticmethod
    def _endpoint(repo, **fields) -> str:
        provider = repo.add_custom_provider("llm", "box")
        repo.set_provider_fields(
            "llm",
            provider,
            [
                ("base_url", "text", "http://box.example/v1"),
                ("api_key", "secret", "k"),
            ]
            + [(key, "text", value) for key, value in fields.items()],
        )
        return provider

    def test_the_cards_own_text_model_runs_in_the_cards_mode(self, config_repo):
        provider = self._endpoint(config_repo, text_model="qwen3", text_mode="gpu")
        config_repo.set_active_llm(provider)
        http = FakeHttpClient(responder=_answer)

        ProviderHub(http=http, config=config_repo).llm().generate_text("hi")

        _method, _url, payload, headers = http.calls[-1]
        assert headers["X-Omnia-Mode"] == "gpu"
        assert payload["model"] == "qwen3"  # the body names the bare id

    def test_a_pinned_model_without_a_mode_leaves_it_to_the_server(self, config_repo):
        provider = self._endpoint(config_repo, text_model="qwen3", text_mode="gpu")
        http = FakeHttpClient(responder=_answer)

        hub = ProviderHub(http=http, config=config_repo)
        hub.llm(provider=provider, model="gemma").generate_text("hi")

        assert "X-Omnia-Mode" not in http.calls[-1][3]

    def test_a_pins_mode_wins_and_builds_its_own_instance(self, config_repo):
        provider = self._endpoint(config_repo, text_model="qwen3", text_mode="gpu")
        hub = ProviderHub(http=FakeHttpClient(responder=_answer), config=config_repo)

        on_cpu = hub.llm(provider=provider, model="qwen3", mode="cpu")
        on_gpu = hub.llm(provider=provider, model="qwen3", mode="gpu")

        assert on_cpu is not on_gpu
        assert hub.llm(provider=provider, model="qwen3", mode="cpu") is on_cpu

    def test_an_image_runs_in_the_cards_image_mode(self, config_repo):
        provider = self._endpoint(
            config_repo, text_model="qwen3", text_mode="gpu", image_mode="cpu"
        )
        config_repo.set_active_llm(provider)
        hub = ProviderHub(http=FakeHttpClient(), config=config_repo)

        built = hub.image_llm()

        assert built._wrapped._mode == "cpu"

    def test_speech_recognition_runs_in_the_defaults_mode(self, config_repo):
        provider = self._endpoint(config_repo, stt_model="whisper-small.en")
        config_repo.set_active_stt(provider, model="whisper-small.en", mode="gpu")
        http = FakeHttpClient(responder=_answer)

        ProviderHub(http=http, config=config_repo).stt().transcribe(b"RIFF")

        assert http.calls[-1][3]["X-Omnia-Mode"] == "gpu"

    def test_a_card_speech_model_runs_in_the_cards_mode(self, config_repo):
        provider = self._endpoint(
            config_repo, stt_model="whisper-small.en", stt_mode="cpu"
        )
        http = FakeHttpClient(responder=_answer)

        ProviderHub(http=http, config=config_repo).stt(provider=provider).transcribe(
            b"RIFF"
        )

        assert http.calls[-1][3]["X-Omnia-Mode"] == "cpu"

    def test_a_speech_pin_names_its_own_mode(self, config_repo):
        provider = self._endpoint(
            config_repo, stt_model="whisper-small.en", stt_mode="cpu"
        )
        http = FakeHttpClient(responder=_answer)

        hub = ProviderHub(http=http, config=config_repo)
        hub.stt(provider=provider, model="whisper-large", mode="gpu").transcribe(b"R")

        assert http.calls[-1][3]["X-Omnia-Mode"] == "gpu"

    def test_omnias_default_sound_is_its_model_mode_and_voice(self, config_repo):
        provider = self._endpoint(config_repo, tts_model="piper-vi", tts_mode="cpu")
        config_repo.set_active_tts(
            provider, model="kokoro-82m", mode="gpu", voice="af_heart"
        )

        config = ProviderHub(config=config_repo).tts()._wrapped._config

        assert (config["model"], config["mode"], config["voice"]) == (
            "kokoro-82m",
            "gpu",
            "af_heart",
        )

    def test_another_tts_model_never_takes_the_cards_mode(self, config_repo):
        provider = self._endpoint(config_repo, tts_model="piper-vi", tts_mode="gpu")

        config = (
            ProviderHub(config=config_repo)
            .tts(provider=provider, model="kokoro-82m")
            ._wrapped._config
        )

        assert (config["model"], config["mode"]) == ("kokoro-82m", "")


class TestASpeechEndpointNamedAlone:
    """An endpoint pinned with no model reads the model Omnia's default gives it (0.20).

    The Pronunciation check's re-check pins an endpoint alone; the take was transcribed with
    ``[stt].endpoint_model``, so the re-check must not say "no speech model chosen" beside it.
    """

    @staticmethod
    def _endpoint(repo, label: str = "box", **fields) -> str:
        return _named_endpoint(repo, label, **fields)

    def test_omnias_default_endpoint_named_alone_uses_its_default_model(
        self, config_repo
    ):
        provider = self._endpoint(config_repo)  # its card names no speech model
        config_repo.set_active_stt(provider, model="whisper-small.en", mode="gpu")
        http = FakeHttpClient(responder=_answer)

        ProviderHub(http=http, config=config_repo).stt(provider=provider).transcribe(
            b"RIFF"
        )

        assert http.calls[-1][3]["X-Omnia-Mode"] == "gpu"

    def test_another_endpoint_without_a_model_still_says_so(self, config_repo):
        default = self._endpoint(config_repo)
        config_repo.set_active_stt(default, model="whisper-small.en")
        other = self._endpoint(config_repo, "other")

        with pytest.raises(ProviderError, match="no speech model chosen"):
            ProviderHub(config=config_repo).stt(provider=other)

    def test_the_plugins_own_model_goes_with_its_endpoint(self, config_repo):
        provider = self._endpoint(config_repo)
        config_repo.set_ai_choice(
            "voice_answer", "stt", AIChoice(provider, "whisper-large", "cpu")
        )
        http = FakeHttpClient(responder=_answer)
        view = ProviderHub(http=http, config=config_repo).for_plugin("voice_answer")

        view.stt(provider=provider).transcribe(b"RIFF")

        assert http.calls[-1][3]["X-Omnia-Mode"] == "cpu"

    def test_the_picker_lists_the_default_model_under_its_endpoint(self, config_repo):
        provider = self._endpoint(config_repo)
        other = self._endpoint(config_repo, "other")
        config_repo.set_active_stt(provider, model="whisper-small.en")
        hub = ProviderHub(config=config_repo)

        assert hub.endpoint_models(provider, "stt") == ["whisper-small.en"]
        assert hub.endpoint_models(other, "stt") == []
        assert hub.endpoint_models(provider, "text") == []

    def test_a_cards_own_model_is_listed_first(self, config_repo):
        provider = self._endpoint(config_repo, stt_model="whisper-tiny")
        config_repo.set_active_stt(provider, model="whisper-small.en")

        assert ProviderHub(config=config_repo).endpoint_models(provider, "stt") == [
            "whisper-tiny"
        ]


class TestASoundsOnlyModelIsNeverASpeechModel:
    """A model that hears sounds (``wav2vec2-phonemes-*``, ADR-101) cannot write words: only
    the Pronunciation check's Sounds mode is ever built one."""

    def test_a_stored_choice_naming_one_falls_back_with_a_warning(
        self, config_repo, caplog
    ):
        provider = _named_endpoint(config_repo, "box")
        config_repo.set_active_stt(provider, model="whisper-small.en")
        config_repo.set_ai_choice(
            "voice_answer", "stt", AIChoice(provider, "wav2vec2-phonemes-large", "cpu")
        )
        view = ProviderHub(config=config_repo).for_plugin("voice_answer")

        with caplog.at_level("WARNING"):
            stt = view.stt()

        assert stt.model == "whisper-small.en"
        assert "hears sounds, not words" in caplog.text

    def test_a_pinned_one_falls_back_too(self, config_repo):
        provider = _named_endpoint(config_repo, "box")
        config_repo.set_active_stt(provider, model="whisper-small.en")

        stt = ProviderHub(config=config_repo).stt(
            provider=provider, model="wav2vec2-phonemes-base"
        )

        assert stt.model == "whisper-small.en"

    def test_with_no_words_model_to_fall_back_on_it_says_so(self, config_repo):
        provider = _named_endpoint(config_repo, "box")
        config_repo.set_active_stt(provider, model="wav2vec2-phonemes-large")

        with pytest.raises(ProviderError, match="no speech model chosen"):
            ProviderHub(config=config_repo).stt()

    def test_sounds_mode_is_built_the_one_it_asks_for(self, config_repo):
        provider = _named_endpoint(config_repo, "box")
        config_repo.set_active_stt(provider, model="whisper-small.en")

        stt = ProviderHub(config=config_repo).stt(
            provider=provider, model="wav2vec2-phonemes-large", sounds=True
        )

        assert stt.model == "wav2vec2-phonemes-large"


def _named_endpoint(repo, label: str, **fields) -> str:
    provider = repo.add_custom_provider("llm", label)
    repo.set_provider_fields(
        "llm",
        provider,
        [
            ("base_url", "text", f"http://{label}.example/v1"),
            ("api_key", "secret", "k"),
        ]
        + [(key, "text", value) for key, value in fields.items()],
    )
    return provider


class TestASentenceEmbeddingChoice:
    """A feature's own sentence-embedding model (Voice Answer's meaning check), ADR-034."""

    @staticmethod
    def _endpoint(repo, label: str, **fields) -> str:
        provider = repo.add_custom_provider("llm", label)
        repo.set_provider_fields(
            "llm",
            provider,
            [
                ("base_url", "text", f"http://{label}.example/v1"),
                ("api_key", "secret", "k"),
            ]
            + [(key, "text", value) for key, value in fields.items()],
        )
        return provider

    @pytest.fixture
    def repo(self, config_repo):
        import omnia.plugins  # noqa: F401  (registers voice_answer, whose need it is)

        default = self._endpoint(
            config_repo, "home", embedding_model="minilm", embedding_mode="cpu"
        )
        config_repo.update_section("embeddings", {"provider": default})
        return config_repo

    def test_without_a_choice_it_is_omnias_default(self, repo):
        config = ProviderHub(config=repo).for_plugin("voice_answer").embedder()._config

        assert (config["base_url"], config["model"], config["mode"]) == (
            "http://home.example/v1",
            "minilm",
            "cpu",
        )

    def test_a_blank_choice_is_omnias_default_too(self, repo):
        repo.set_ai_choice("voice_answer", "embeddings", AIChoice())

        config = ProviderHub(config=repo).for_plugin("voice_answer").embedder()._config

        assert (config["model"], config["mode"]) == ("minilm", "cpu")

    def test_the_features_endpoint_model_and_mode_win(self, repo):
        other = self._endpoint(repo, "gpu", embedding_model="bge-small")
        repo.set_ai_choice(
            "voice_answer", "embeddings", AIChoice(other, "bge-m3", "gpu")
        )

        config = ProviderHub(config=repo).for_plugin("voice_answer").embedder()._config

        assert (config["base_url"], config["model"], config["mode"]) == (
            "http://gpu.example/v1",
            "bge-m3",
            "gpu",
        )

    def test_a_chosen_model_never_takes_the_cards_mode(self, repo):
        # The default's endpoint runs its card's model on the CPU; another model of it is
        # left to the server.
        provider = repo.embeddings_settings().provider
        repo.set_ai_choice("voice_answer", "embeddings", AIChoice(provider, "bge-m3"))

        config = ProviderHub(config=repo).for_plugin("voice_answer").embedder()._config

        assert (config["model"], config["mode"]) == ("bge-m3", "")

    def test_the_model_it_reaches_is_named_before_asking(self, repo):
        hub = ProviderHub(config=repo)
        other = self._endpoint(repo, "gpu")
        repo.set_ai_choice(
            "voice_answer",
            "embeddings",
            AIChoice(other, "paraphrase-multilingual-minilm-l12-v2"),
        )

        assert hub.embedding_model() == "minilm"
        assert (
            hub.for_plugin("voice_answer").embedding_model()
            == "paraphrase-multilingual-minilm-l12-v2"
        )

    def test_another_feature_and_the_unscoped_hub_keep_omnias_default(self, repo):
        other = self._endpoint(repo, "gpu")
        repo.set_ai_choice("voice_answer", "embeddings", AIChoice(other, "bge-m3"))
        hub = ProviderHub(config=repo)

        for view in (hub, hub.for_plugin("phrase_check")):
            assert view.embedder()._config["model"] == "minilm"

    def test_the_mode_rides_each_requests_header(self, repo):
        other = self._endpoint(repo, "gpu")
        repo.set_ai_choice(
            "voice_answer", "embeddings", AIChoice(other, "bge-m3", "gpu")
        )

        def answer(method, url, payload, headers):
            vectors = [{"index": i, "embedding": [1.0]} for i in range(2)]
            return json.dumps({"data": vectors}).encode()

        http = FakeHttpClient(responder=answer)
        hub = ProviderHub(http=http, config=repo).for_plugin("voice_answer")

        assert hub.embedder().embed(["a", "b"]) == [[1.0], [1.0]]
        _method, url, payload, headers = http.calls[-1]
        assert url == "http://gpu.example/v1/embeddings"
        assert payload["model"] == "bge-m3"
        assert headers["X-Omnia-Mode"] == "gpu"


class TestThePageReader:
    """The model that reads the text in pictures: an endpoint card's own row (ADR-148)."""

    def test_the_first_endpoint_whose_card_names_one_reads(self, config_repo):
        _named_endpoint(config_repo, "plain")
        _named_endpoint(config_repo, "box", ocr_model="pp-ocrv6-small", ocr_mode="cpu")

        reader = ProviderHub(config=config_repo).page_reader()

        assert reader.model == "pp-ocrv6-small"
        assert (reader._config["base_url"], reader._config["mode"]) == (
            "http://box.example/v1",
            "cpu",
        )

    def test_this_computers_omnia_infer_comes_first(self, config_repo, monkeypatch):
        from omnia.core.system.native_runtimes import wakers

        monkeypatch.setitem(wakers.RUNTIME_WAKERS, "omnia_infer", object())
        _named_endpoint(config_repo, "box", ocr_model="other")
        _named_endpoint(
            config_repo, "here", ocr_model="pp-ocrv6-small", runtime="omnia_infer"
        )

        assert ProviderHub(config=config_repo).page_reader().model == "pp-ocrv6-small"

    def test_with_none_chosen_the_first_read_says_where_to_pick_one(self, config_repo):
        _named_endpoint(config_repo, "plain")
        reader = ProviderHub(config=config_repo).page_reader()

        with pytest.raises(ProviderError, match="Text-in-pictures model"):
            reader.read(b"x")


class TestSpeechDetector:
    """Which endpoint tells speech from noise (ADR-149): a choice's own, else the card's, this
    computer's omnia-infer first."""

    @pytest.fixture
    def here(self, config_repo, monkeypatch):
        from omnia.core.system.native_runtimes import wakers

        monkeypatch.setitem(wakers.RUNTIME_WAKERS, "omnia_infer", object())

        def add(**card):
            return _named_endpoint(config_repo, "here", runtime="omnia_infer", **card)

        return add

    def test_the_choice_is_asked_in_its_mode(self, config_repo):
        box = _named_endpoint(config_repo, "box", vad_model="card-model")

        detector = ProviderHub(config=config_repo).speech_detector(box, "own", "cpu")

        assert detector.model == "own"
        assert detector._config["mode"] == "cpu"
        assert detector._config["served_here"] is False

    def test_by_default_this_computers_card_comes_first(self, config_repo, here):
        _named_endpoint(config_repo, "box", vad_model="far")
        here(vad_model="near", vad_mode="cpu")

        detector = ProviderHub(config=config_repo).speech_detector()

        assert detector.model == "near" and detector._config["served_here"] is True

    def test_this_computers_first_installed_model_when_no_card_names_one(
        self, config_repo, here
    ):
        _named_endpoint(config_repo, "box")
        here()

        detector = ProviderHub(config=config_repo).speech_detector()

        assert detector.model == ""
        assert detector._config["base_url"] == "http://here.example/v1"

    def test_a_server_elsewhere_with_no_model_named_is_not_guessed_at(
        self, config_repo
    ):
        _named_endpoint(config_repo, "box")

        assert ProviderHub(config=config_repo).speech_detector()._config == {}


class TestHearingAids:
    """What a listener may ask an endpoint beyond a transcript (omnia-infer 1.3): the Scoring
    model's scores, and sound-alikes from the learner's endpoints, the speech one first.
    """

    def test_the_scorer_asks_the_chosen_endpoint_and_model_in_its_mode(
        self, config_repo
    ):
        home = _named_endpoint(config_repo, "home")

        scorer = ProviderHub(config=config_repo).transcript_scorer(
            home, "whisper-base", "cpu"
        )

        assert scorer.model == "whisper-base"
        assert (scorer._config["base_url"], scorer._config["mode"]) == (
            "http://home.example/v1",
            "cpu",
        )

    def test_sound_alikes_ask_the_speech_endpoint_first(self, config_repo):
        import omnia.plugins  # noqa: F401  (registers voice_answer)

        _named_endpoint(config_repo, "box")
        speech = _named_endpoint(config_repo, "home")
        config_repo.set_ai_choice(
            "voice_answer", "stt", AIChoice(speech, "whisper-base")
        )

        lookup = (
            ProviderHub(config=config_repo).for_plugin("voice_answer").sound_alikes()
        )

        assert [c["base_url"] for c in lookup._configs] == [
            "http://home.example/v1",
            "http://box.example/v1",
        ]


class TestCanScore:
    """Whether the speech model scores, known without a request (the Acoustic check's default
    Scoring model): its endpoint's catalog as a picker read it, and no refusal since."""

    @pytest.fixture(autouse=True)
    def _fresh_catalogs(self):
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

        EndpointModelLister.forget()
        yield
        EndpointModelLister.forget()

    @staticmethod
    def _catalog_http(*capabilities):
        """An omnia-infer whose catalog names ``whisper-base`` with ``capabilities``."""
        from urllib.parse import urlsplit

        from tests.core.system.native_runtimes.omnia_infer.report import samples

        whisper = samples.model(
            "whisper-base",
            "stt",
            "whisper-base",
            150,
            {"cpu": samples.mode(env="prepared", weights="present", weights_mib=150)},
        )
        whisper["capabilities"] = list(capabilities)
        answers = {
            "/health": samples.HEALTH,
            "/admin/machine": samples.MACHINE,
            "/admin/models": {
                "models": [whisper],
                "disk": {"weights_mib": 0, "envs_mib": 0, "free_mib": 0},
                "can_manage": True,
            },
        }

        def answer(method, url, params, headers):
            path = urlsplit(url).path
            for suffix, found in answers.items():
                if path.endswith(suffix):
                    return (
                        json.dumps(found).encode() if method == "get_bytes" else found
                    )
            raise ProviderError(f"HTTP 404 from {url}", status_code=404)

        return FakeHttpClient(responder=answer)

    @classmethod
    def _picker_read(cls, hub, provider, *capabilities):
        """A model picker listed ``provider``'s speech models: its catalog was read, naming
        ``whisper-base`` with ``capabilities``."""
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

        http = cls._catalog_http(*capabilities)
        EndpointModelLister(hub.llm_settings(), http=lambda: http).fetch(
            provider, "stt"
        )

    def test_a_model_its_endpoint_s_catalog_lists_as_scoring_scores(self, config_repo):
        home = _named_endpoint(config_repo, "home")
        hub = ProviderHub(config=config_repo)
        self._picker_read(hub, home, "prompt", "score")

        assert hub.can_score(home, "whisper-base")

    def test_one_whose_catalog_lists_no_score_does_not(self, config_repo):
        home = _named_endpoint(config_repo, "home")
        hub = ProviderHub(config=config_repo)
        self._picker_read(hub, home, "prompt", "word_timestamps")

        assert not hub.can_score(home, "whisper-base")

    def test_nothing_is_known_before_a_picker_read_the_catalog(self, config_repo):
        home = _named_endpoint(config_repo, "home")
        http = FakeHttpClient()

        assert not ProviderHub(http=http, config=config_repo).can_score(
            home, "whisper-base"
        )
        assert http.calls == []

    def test_a_cloud_service_never_scores(self, config_repo):
        assert not ProviderHub(config=config_repo).can_score("openai", "whisper-1")

    def test_an_endpoint_that_refused_to_score_is_not_asked_again(self, config_repo):
        from omnia.core.intelligence.providers.infer.hearing import ScoreSupport

        home = _named_endpoint(config_repo, "home")
        hub = ProviderHub(config=config_repo)
        self._picker_read(hub, home, "prompt", "score")

        ScoreSupport.refuse("http://home.example/v1", "whisper-base")

        assert not hub.can_score(home, "whisper-base")


class TestReadingACatalog:
    """``read_catalog`` (TODO 71): the speech endpoint's catalog read once, off the Qt thread,
    so scoring by default is known with no model picker drawn this session."""

    @pytest.fixture(autouse=True)
    def _fresh_catalogs(self):
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

        EndpointModelLister.forget()
        yield
        EndpointModelLister.forget()

    @staticmethod
    def _served(monkeypatch, http) -> None:
        """The catalog reader's HTTP client is ``http``."""
        from omnia.core.intelligence.providers.endpoints import model_listing

        monkeypatch.setattr(model_listing, "UrllibHttpClient", lambda **_kw: http)

    def test_once_read_its_scoring_model_scores(self, config_repo, monkeypatch):
        home = _named_endpoint(config_repo, "home")
        hub = ProviderHub(config=config_repo)
        self._served(monkeypatch, TestCanScore._catalog_http("prompt", "score"))
        assert not hub.can_score(home, "whisper-base")

        hub.read_catalog(home)

        assert hub.can_score(home, "whisper-base")

    def test_an_endpoint_that_cannot_be_reached_stays_unknown(
        self, config_repo, monkeypatch
    ):
        home = _named_endpoint(config_repo, "home")
        hub = ProviderHub(config=config_repo)

        def refuse(*_args):
            raise ProviderError("connection refused")

        self._served(monkeypatch, FakeHttpClient(responder=refuse))

        hub.read_catalog(home)  # no raise: the lister logs it

        assert not hub.can_score(home, "whisper-base")

    def test_a_cloud_service_is_never_asked(self, config_repo, monkeypatch):
        http = FakeHttpClient()
        self._served(monkeypatch, http)

        ProviderHub(config=config_repo).read_catalog("openai")

        assert http.calls == []


class TestTheLiveSpeechProvider:
    """``streaming_stt`` (ADR-120): the speech choice's endpoint model over omnia-infer's live
    transcription; none for a cloud service."""

    def test_an_endpoint_choice_streams_with_its_model_and_mode(self, config_repo):
        from omnia.core.intelligence.providers.infer.streaming import InferStreamingSTT

        provider = _named_endpoint(config_repo, "box")
        config_repo.set_ai_choice(
            "assistant", "stt", AIChoice(provider, "parakeet-tdt-0.6b-v2", "gpu")
        )
        view = ProviderHub(config=config_repo).for_plugin("assistant")

        live = view.streaming_stt()

        assert isinstance(live, InferStreamingSTT)
        assert live.model == "parakeet-tdt-0.6b-v2" and live.base_url

    def test_a_cloud_choice_has_no_live_provider(self, config_repo):
        config_repo.set_active_stt("openai", model="whisper-1")
        assert ProviderHub(config=config_repo).streaming_stt() is None

    def test_no_choice_at_all_is_the_same_error_as_stt(self):
        with pytest.raises(ProviderError):
            ProviderHub().streaming_stt()
