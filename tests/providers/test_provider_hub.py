"""ProviderHub: the nested-config → flat-factory projection and the google_cloud auth bridge.

These guard the central design decisions of the per-provider config refactor: the hub (not
the factory) flattens the active ``[llm.<provider>]`` subsection (mapping ``text_model`` →
``model``), bridges the Google auth from ``[llm.gemini_vertex]`` into google_cloud TTS, and
defers an unknown provider to the factory's clear error (so config load never bricks).
"""

from __future__ import annotations

import pytest
from conftest import FakeHttpClient

from omnia.core.config.models import (
    GeminiLLMSettings,
    GeminiVertexLLMSettings,
    LLMSettings,
    OpenAICompatibleLLMSettings,
    TTSSettings,
)
from omnia.core.providers import (
    ProviderCache,
    ProviderError,
    ProviderHub,
    split_provider_voice,
)


class TestProviderHub:
    def test_llm_config_projects_active_subsection_and_maps_text_model(self):
        settings = LLMSettings(
            provider="openrouter",
            openrouter=OpenAICompatibleLLMSettings(
                api_key="k", base_url="https://o/api/v1", text_model="x/y"
            ),
        )
        config = ProviderHub(settings)._llm_config()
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
        config = ProviderHub(settings)._llm_config()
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
        auth = ProviderHub(llm)._vertex_auth()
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
