"""The hub reads a stored choice naming a deleted 0.5 engine as THIS computer's omnia-infer
endpoint and its 0.6 model: one test per row of §5.4, through ``ProviderHub`` itself."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers import ProviderError, ProviderHub
from omnia.core.intelligence.providers.hub import ProviderConfigs
from omnia.core.intelligence.providers.hub.views.accounts import sound_row
from omnia.core.intelligence.providers.presets import AIChoice
from tests.conftest import FakeHttpClient

_LOCAL = "custom:omnia-infer (local)"


@pytest.fixture
def repo(config_repo):
    """A repository with this computer's omnia-infer endpoint added in Keys (ADR-068)."""
    config_repo.add_custom_provider("llm", "omnia-infer (local)")
    config_repo.set_provider_fields(
        "llm",
        _LOCAL,
        [
            ("base_url", "text", "http://127.0.0.1:8771/v1"),
            ("api_key", "secret", "k" * 20),
            ("runtime", "text", "omnia_infer"),
        ],
    )
    return config_repo


def _hub(repo) -> ProviderHub:
    return ProviderHub(http=FakeHttpClient(), config=repo)


def _tts_config(hub: ProviderHub, provider: str, voice: str = "") -> dict:
    """The config the hub's TTS provider was built from (the infer provider keeps it)."""
    built = hub.tts(provider=provider, voice=voice)
    return built._wrapped._config  # RecordingTTSProvider → InferTTSProvider


class TestSpeechRecognition:
    def test_an_unpinned_faster_whisper_default_is_translated(self, repo):
        # No pin, no preset: [stt].provider itself names the deleted engine.
        repo.update_section(
            "stt",
            {"provider": "faster_whisper", "faster_whisper": {"model": "small.en"}},
        )

        built = _hub(repo).stt()

        assert built.name == "openai_compatible"
        assert built._model == "whisper-small.en"

    def test_any_size_becomes_whisper_of_that_size(self, repo):
        repo.update_section(
            "stt",
            {"provider": "faster_whisper", "faster_whisper": {"model": "medium"}},
        )

        assert _hub(repo).stt()._model == "whisper-medium"

    def test_a_pin_naming_it_is_translated_too(self, repo):
        # Voice Answer's re-check / the pronunciation check pin it.
        built = _hub(repo).stt(provider="faster_whisper", model="tiny.en")

        assert built._model == "whisper-tiny.en"

    def test_with_no_local_endpoint_it_names_the_three_steps(self, config_repo):
        config_repo.update_section("stt", {"provider": "faster_whisper"})

        with pytest.raises(ProviderError, match="omnia-infer"):
            _hub(config_repo).stt()

    def test_a_stale_endpoint_model_is_never_fed_into_the_size(self, repo):
        # The learner once pinned a custom endpoint's model (`[stt].endpoint_model`), then
        # switched back to faster_whisper; the writer never clears endpoint_model (ADR-010).
        # An unpinned call must resolve from `[stt.faster_whisper].model`, not double-prefix
        # the stale endpoint id into `whisper-whisper-small.en`.
        repo.update_section(
            "stt",
            {
                "provider": "faster_whisper",
                "endpoint_model": "whisper-small.en",
                "faster_whisper": {"model": "small.en"},
            },
        )

        assert _hub(repo).stt()._model == "whisper-small.en"


class TestVoices:
    def test_a_piper_voice_is_a_model_that_speaks_its_one_voice(self, repo):
        config = _tts_config(_hub(repo), "piper", "vi_VN-vais1000-medium")

        assert config["model"] == "piper-vi_VN-vais1000-medium"
        assert config["fixed_voice"] == "default"
        assert config["mode"] == "cpu"

    def test_piper_with_no_voice_reads_its_saved_default_voice(self, repo):
        repo.update_section("tts", {"piper": {"model": "en_US-amy-medium.onnx"}})

        assert _tts_config(_hub(repo), "piper")["model"] == "piper-en_US-amy-medium"

    def test_a_piper_path_is_kept_for_the_learner_to_pick_a_voice(self, repo):
        with pytest.raises(ProviderError, match="piper"):
            _hub(repo).tts(provider="piper", voice="/voices/my.onnx")

    def test_two_piper_voices_are_two_models(self, repo):
        hub = _hub(repo)

        assert hub.tts(provider="piper", voice="a") is not hub.tts(
            provider="piper", voice="b"
        )

    def test_kokoro_carries_its_saved_voice_and_mode(self, repo):
        repo.update_section("tts", {"kokoro": {"voice": "af_heart", "device": "cuda"}})

        config = _tts_config(_hub(repo), "kokoro")

        assert (config["model"], config["voice"], config["mode"]) == (
            "kokoro-82m",
            "af_heart",
            "gpu",
        )

    def test_kokoro_auto_device_is_the_servers_choice(self, repo):
        repo.update_section("tts", {"kokoro": {"device": "auto"}})

        assert _tts_config(_hub(repo), "kokoro")["mode"] == ""

    def test_a_remote_kokoro_server_stays_an_openai_compatible_endpoint(self, repo):
        repo.update_section(
            "tts", {"kokoro": {"base_url": "http://kokoro.example/v1", "voice": "af"}}
        )

        repo.update_section("tts", {"openai_compatible": {"api_key": "k"}})
        config = _hub(repo)._configs.tts_config("kokoro")

        assert (config["provider"], config["base_url"], config["voice"]) == (
            "openai_compatible",
            "http://kokoro.example/v1",
            "af",
        )

    def test_viettts_wins_over_the_cards_own_sound_model(self, repo):
        # Vietnamese text must never reach the card's English voice model.
        repo.set_provider_fields(
            "llm",
            _LOCAL,
            [("tts_model", "text", "kokoro-82m"), ("tts_mode", "text", "gpu")],
        )

        config = _tts_config(_hub(repo), "viettts", "nu-nhe-nhang")

        assert (config["model"], config["mode"], config["voice"]) == (
            "vieneu-tts-v3-turbo",
            "cpu",
            "",  # its voices went with viet-tts: the new model's own default
        )

    def test_viettts_at_its_old_local_default_still_runs_through_omnia_infer(
        self, repo
    ):
        # The pre-0.6 default (every untouched/synced section carries it) is never a signal
        # of a learner's own remote server — unlike kokoro, whose default is empty.
        repo.update_section(
            "tts", {"viettts": {"base_url": "http://localhost:8298/v1"}}
        )

        config = _tts_config(_hub(repo), "viettts", "nu-nhe-nhang")

        assert config["model"] == "vieneu-tts-v3-turbo"

    def test_a_remote_viettts_server_stays_an_openai_compatible_endpoint(self, repo):
        repo.update_section(
            "tts",
            {"viettts": {"base_url": "http://vietts.example/v1", "voice": "nu"}},
        )
        repo.update_section("tts", {"openai_compatible": {"api_key": "k"}})

        config = _hub(repo)._configs.tts_config("viettts")

        assert (config["provider"], config["base_url"], config["voice"]) == (
            "openai_compatible",
            "http://vietts.example/v1",
            "nu",
        )

    def test_an_auto_detect_piper_entry_speaks_through_its_model(self, repo):
        repo.update_section(
            "tts", {"auto_voices": {"vi": "piper:vi_VN-vais1000-medium"}}
        )
        hub = _hub(repo)

        provider, voice = hub.resolve_auto_voice("vi")
        config = _tts_config(hub, provider, voice)

        assert (provider, voice) == ("piper", "vi_VN-vais1000-medium")
        assert config["model"] == "piper-vi_VN-vais1000-medium"
        assert config["fixed_voice"] == "default"

    def test_with_no_local_endpoint_it_names_the_three_steps(self, config_repo):
        with pytest.raises(ProviderError, match="omnia-infer"):
            _hub(config_repo).tts(provider="viettts")


class TestTheTranslatedProviderSpeaks:
    def test_a_fixed_voice_wins_over_the_callers(self, repo, monkeypatch):
        from omnia.core.intelligence.providers.infer.tts import InferTTSProvider

        sent: list = []

        class _Client:
            def speak(self, request):
                sent.append(request)
                return b"mp3"

        built = _hub(repo).tts(provider="piper", voice="vi_VN-vais1000-medium")
        inner = built._wrapped
        assert isinstance(inner, InferTTSProvider)
        monkeypatch.setattr(inner._factory, "client", lambda config: _Client())

        inner.synthesize("xin chào", voice="vi_VN-vais1000-medium")

        assert (sent[0].model, sent[0].voice) == (
            "piper-vi_VN-vais1000-medium",
            "default",
        )

    def test_kokoros_saved_voice_is_used_when_the_call_names_none(
        self, repo, monkeypatch
    ):
        repo.update_section("tts", {"kokoro": {"voice": "af_heart"}})
        sent: list = []

        class _Client:
            def speak(self, request):
                sent.append(request)
                return b"mp3"

        inner = _hub(repo).tts(provider="kokoro")._wrapped
        monkeypatch.setattr(inner._factory, "client", lambda config: _Client())

        inner.synthesize("hello")

        assert sent[0].voice == "af_heart"


class TestTheUsageOfADeletedEngine:
    """Counted under the endpoint, the model and the voice that speak for it now."""

    @pytest.mark.parametrize(
        ("engine", "voice", "model", "heard"),
        [
            ("kokoro", "af_heart", "kokoro-82m", "af_heart"),
            (
                "piper",
                "vi_VN-vais1000-medium",
                "piper-vi_VN-vais1000-medium",
                "default",
            ),
        ],
    )
    def test_the_recorded_row_is_the_one_the_table_lists(
        self, repo, engine, voice, model, heard
    ):
        source = _hub(repo).tts(provider=engine, voice=voice)._source
        row = sound_row(ProviderConfigs(repo), engine, "", voice)

        assert (source.provider, source.model) == (_LOCAL, model)
        assert source.spoken(voice) == heard
        assert (row["provider"], row["model"], row["voice"]) == (_LOCAL, model, heard)

    def test_a_server_of_the_learner_s_own_keeps_the_engine_s_name(self, repo):
        repo.update_section("tts", {"kokoro": {"base_url": "http://127.0.0.1:9/v1"}})

        row = sound_row(ProviderConfigs(repo), "kokoro", "", "af_heart")

        assert (row["provider"], row["model"]) == ("kokoro", "kokoro")


class TestSentenceVectors:
    def test_with_nothing_chosen_the_local_cards_row_is_used(self, repo):
        repo.set_provider_fields(
            "llm",
            _LOCAL,
            [
                ("embedding_model", "text", "all-minilm-l6-v2"),
                ("embedding_mode", "text", "cpu"),
            ],
        )

        config = _hub(repo).embedder()._config

        assert (config["model"], config["mode"]) == ("all-minilm-l6-v2", "cpu")

    def test_no_model_is_ever_assumed(self, repo):
        assert "model" not in _hub(repo).embedder()._config

    def test_a_chosen_endpoint_and_model_win(self, repo):
        repo.set_provider_fields("llm", _LOCAL, [("embedding_model", "text", "a")])
        repo.update_section(
            "embeddings", {"provider": _LOCAL, "model": "b", "mode": "gpu"}
        )

        config = _hub(repo).embedder()._config

        assert (config["model"], config["mode"]) == ("b", "gpu")


def test_an_unrelated_choice_is_untouched(repo):
    hub = _hub(repo)

    repo.update_section("stt", {"provider": "openai", "openai": {"api_key": "k"}})

    assert hub.stt().name == "openai_compatible"
    assert hub.preset_choice("stt") == AIChoice()


class TestAnEndpointAsTheSoundDefault:
    def test_its_voice_is_kept_beside_the_choice_and_spoken_by_default(self, repo):
        repo.set_provider_fields("llm", _LOCAL, [("tts_model", "text", "kokoro-82m")])
        repo.set_active_tts(_LOCAL, voice="af_heart")

        config = _tts_config(_hub(repo), "")

        assert (config["model"], config["voice"]) == ("kokoro-82m", "af_heart")
        assert repo.tts_settings().endpoint_voice == "af_heart"
