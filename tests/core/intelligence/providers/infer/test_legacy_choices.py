"""``LegacyChoiceTranslator``: the per-machine conversions of §5.4 (ADR-010/ADR-022)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.legacy_choices import (
    LegacyChoiceTranslator,
)
from omnia.core.intelligence.providers.presets import AIChoice


def _add_local_endpoint(config_repo, label: str = "omnia-infer (local)") -> str:
    config_repo.add_custom_provider("llm", label)
    config_repo.set_provider_fields(
        "llm",
        f"custom:{label}",
        [
            ("base_url", "text", "http://127.0.0.1:8771/v1"),
            ("api_key", "secret", "k" * 20),
            ("runtime", "text", "omnia_infer"),
        ],
    )
    return f"custom:{label}"


class TestNoLocalEndpoint:
    """D2: no implicit local provider — using the choice raises the three-step message."""

    def test_stt_raises_naming_the_three_steps(self, config_repo):
        translator = LegacyChoiceTranslator(config_repo)
        with pytest.raises(ProviderError) as excinfo:
            translator.stt(AIChoice("faster_whisper", "small.en"))
        message = str(excinfo.value)
        assert "omnia-infer" in message and "Keys" in message and "small.en" in message

    def test_tts_raises_too(self, config_repo):
        translator = LegacyChoiceTranslator(config_repo)
        with pytest.raises(ProviderError):
            translator.tts(AIChoice("viettts", ""))


class TestWithALocalEndpoint:
    def test_faster_whisper_becomes_the_endpoints_whisper_model(self, config_repo):
        endpoint = _add_local_endpoint(config_repo)
        config_repo.update_section(
            "stt", {"faster_whisper": {"model": "medium.en", "device": "cpu"}}
        )

        choice = LegacyChoiceTranslator(config_repo).stt(AIChoice("faster_whisper", ""))

        assert choice == AIChoice(endpoint, "whisper-medium.en", "cpu")

    def test_faster_whisper_cuda_reads_as_gpu(self, config_repo):
        endpoint = _add_local_endpoint(config_repo)
        config_repo.update_section(
            "stt", {"faster_whisper": {"model": "tiny", "device": "cuda"}}
        )

        choice = LegacyChoiceTranslator(config_repo).stt(AIChoice("faster_whisper", ""))

        assert choice == AIChoice(endpoint, "whisper-tiny", "gpu")

    def test_an_explicit_model_pin_overrides_the_stored_one(self, config_repo):
        endpoint = _add_local_endpoint(config_repo)
        config_repo.update_section("stt", {"faster_whisper": {"model": "small.en"}})

        choice = LegacyChoiceTranslator(config_repo).stt(
            AIChoice("faster_whisper", "large-v3")
        )

        assert choice == AIChoice(endpoint, "whisper-large-v3", "cpu")

    def test_piper_voice_becomes_its_own_catalog_model(self, config_repo):
        endpoint = _add_local_endpoint(config_repo)
        config_repo.update_section(
            "tts", {"piper": {"model": "vi_VN-vais1000-medium.onnx"}}
        )

        choice = LegacyChoiceTranslator(config_repo).tts(AIChoice("piper", ""))

        assert choice == AIChoice(endpoint, "piper-vi_VN-vais1000-medium", "cpu")

    def test_an_absolute_piper_path_is_kept_as_saved(self, config_repo):
        _add_local_endpoint(config_repo)
        config_repo.update_section(
            "tts", {"piper": {"model": "/home/me/voices/x.onnx"}}
        )

        original = AIChoice("piper", "/home/me/voices/x.onnx")
        assert LegacyChoiceTranslator(config_repo).tts(original) is original

    def test_kokoro_becomes_kokoro_82m(self, config_repo):
        endpoint = _add_local_endpoint(config_repo)
        config_repo.update_section("tts", {"kokoro": {"device": "cuda"}})

        choice = LegacyChoiceTranslator(config_repo).tts(AIChoice("kokoro", ""))

        assert choice == AIChoice(endpoint, "kokoro-82m", "gpu")

    def test_kokoro_auto_device_leaves_the_mode_to_the_server(self, config_repo):
        endpoint = _add_local_endpoint(config_repo)
        config_repo.update_section("tts", {"kokoro": {"device": "auto"}})

        choice = LegacyChoiceTranslator(config_repo).tts(AIChoice("kokoro", ""))

        assert choice == AIChoice(endpoint, "kokoro-82m", "")

    def test_viettts_becomes_vieneu(self, config_repo):
        endpoint = _add_local_endpoint(config_repo)
        choice = LegacyChoiceTranslator(config_repo).tts(AIChoice("viettts", ""))
        assert choice == AIChoice(endpoint, "vieneu-tts-v3-turbo", "cpu")

    def test_an_unrelated_choice_is_untouched(self, config_repo):
        _add_local_endpoint(config_repo)
        choice = AIChoice("gemini", "gemini-2.5-flash")
        assert LegacyChoiceTranslator(config_repo).stt(choice) is choice
        assert LegacyChoiceTranslator(config_repo).tts(choice) is choice


class TestRemoteTtsConfig:
    """``remote_tts_config``: the one case §5.4 leaves OUTSIDE omnia-infer — a Kokoro or
    viet-tts server pointed at the learner's own address, not the managed runtime's."""

    def test_a_remote_kokoro_server_is_not_omnia_infers(self, config_repo):
        config_repo.update_section(
            "tts", {"kokoro": {"base_url": "http://other-kokoro:9/v1", "voice": "af"}}
        )

        config = LegacyChoiceTranslator(config_repo).remote_tts_config("kokoro")

        assert config == {
            "provider": "openai_compatible",
            "base_url": "http://other-kokoro:9/v1",
            "model": "kokoro",
            "voice": "af",
        }

    def test_a_local_kokoro_has_no_remote_config(self, config_repo):
        config_repo.update_section("tts", {"kokoro": {"device": "cuda"}})

        assert LegacyChoiceTranslator(config_repo).remote_tts_config("kokoro") is None

    def test_a_remote_viettts_server_is_not_omnia_infers(self, config_repo):
        config_repo.update_section(
            "tts", {"viettts": {"base_url": "http://vietts.example/v1"}}
        )

        config = LegacyChoiceTranslator(config_repo).remote_tts_config(
            "viettts", "nu-nhe-nhang"
        )

        assert config == {
            "provider": "openai_compatible",
            "base_url": "http://vietts.example/v1",
            "model": "tts-1",
            "voice": "nu-nhe-nhang",
        }

    def test_viettts_at_its_old_local_default_has_no_remote_config(self, config_repo):
        # Every untouched/synced section already carries this value (unlike kokoro's empty
        # default): it is never, by itself, a signal of a learner's own remote server.
        config_repo.update_section(
            "tts", {"viettts": {"base_url": "http://localhost:8298/v1"}}
        )

        assert LegacyChoiceTranslator(config_repo).remote_tts_config("viettts") is None

    def test_an_unrelated_provider_has_no_remote_config(self, config_repo):
        assert LegacyChoiceTranslator(config_repo).remote_tts_config("piper") is None


class TestByKind:
    """``of_kind``: what a picker reads a stored choice of one kind as, the hub's way."""

    def test_a_speech_choice_of_the_deleted_engine_is_translated(self, config_repo):
        endpoint = _add_local_endpoint(config_repo)

        choice = LegacyChoiceTranslator(config_repo).of_kind(
            "stt", AIChoice("faster_whisper", "tiny")
        )

        assert (choice.provider, choice.model) == (endpoint, "whisper-tiny")

    def test_any_other_choice_is_left_as_it_is(self, config_repo):
        translator = LegacyChoiceTranslator(config_repo)

        assert translator.of_kind("text", AIChoice("gemini", "x")) == AIChoice(
            "gemini", "x"
        )
        assert translator.of_kind("stt", AIChoice("openai", "whisper-1")) == AIChoice(
            "openai", "whisper-1"
        )

    def test_with_no_local_endpoint_it_raises_like_the_hub(self, config_repo):
        with pytest.raises(ProviderError):
            LegacyChoiceTranslator(config_repo).of_kind(
                "stt", AIChoice("faster_whisper", "tiny")
            )
