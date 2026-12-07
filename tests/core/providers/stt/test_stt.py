"""Speech-to-text providers: registration pins, request shape, and the local sidecar flow.

HTTP is the conftest fake and the native runtime a scripted manager: nothing here records,
spawns a process, downloads a model or reaches the network.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omnia.core.network.http import MultipartFile, UrllibHttpClient, encode_multipart
from omnia.core.providers import ProviderHub
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.stt import (
    LOCAL_STT_PROVIDER,
    STT_REGISTRY,
    Transcript,
    available_keyless_stt_providers,
    available_stt_providers_requiring_api,
)
from omnia.core.providers.stt.faster_whisper import FasterWhisperSTT
from omnia.core.providers.stt.openai_compatible import OpenAICompatibleSTT
from omnia.core.runtime.speech.server import speech_server
from omnia.core.runtime.speech.sidecar import (
    SERVER_SCRIPT,
    SPEC,
    LocalEmbedder,
    SpeechSidecar,
    local_model_names,
    local_model_size_mb,
)
from tests.conftest import FakeHttpClient

# Typed out by hand: a registered name is a persisted config value ([stt.<name>]), so a rename
# is a migration and must show up as a failing diff here, not pass a derived check.


class _FakeManager:
    """Records the runtime calls in order; ``installed`` decides ``require_installed``."""

    def __init__(self, venv: Path, installed: bool = True) -> None:
        self.venv = venv
        self.installed = installed
        self.calls: list[str] = []

    def require_installed(self, spec) -> None:
        self.calls.append(f"require:{spec.name}")
        if not self.installed:
            raise ProviderError(
                f"{spec.label} isn't installed — enable it in Advanced."
            )

    def ensure_running(self, spec):
        self.calls.append(f"run:{spec.name}")
        return "127.0.0.1", 4321

    def venv_dir(self, spec) -> Path:
        return self.venv


def _sidecar(tmp_path: Path, http=None, installed: bool = True) -> SpeechSidecar:
    return SpeechSidecar(
        manager=_FakeManager(tmp_path, installed),
        http=http or FakeHttpClient(json={"text": "hello", "confidence": 0.9}),
    )


def _mark_verified(venv: Path, name: str) -> None:
    marker = venv / "models" / speech_server.VERIFIED_DIR / name
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("ok")


class TestRegistration:
    def test_the_local_engine_is_the_only_keyless_one(self):
        assert available_keyless_stt_providers() == ["faster_whisper"]
        assert set(available_stt_providers_requiring_api()) == {
            "openai",
            "openai_compatible",
        }

    def test_from_config_is_defined_on_each_class_not_inherited(self):
        # FasterWhisperSTT subclasses OpenAICompatibleSTT; inheriting its builder would demand
        # an api_key from a provider that has none (the ADR-014 Vertex trap).
        for cls in STT_REGISTRY.classes():
            assert "from_config" in vars(cls), cls.__name__

    def test_openai_family_shares_one_class(self):
        assert STT_REGISTRY["openai"] is OpenAICompatibleSTT
        assert STT_REGISTRY["openai_compatible"] is OpenAICompatibleSTT

    def test_the_registry_default_is_the_local_engine(self):
        assert isinstance(STT_REGISTRY.create({}), FasterWhisperSTT)

    def test_the_local_engine_is_registered_under_its_one_name(self):
        # The pickers and Voice Answer's older settings name it through this constant.
        assert STT_REGISTRY[LOCAL_STT_PROVIDER] is FasterWhisperSTT

    def test_an_unknown_provider_fails_loudly(self):
        with pytest.raises(ProviderError, match="Unknown STT provider"):
            STT_REGISTRY.create({"provider": "nope"})


class TestMultipartEncoding:
    def test_body_frames_fields_then_files_with_crlf(self):
        body, content_type = encode_multipart(
            {"model": "whisper-1"},
            {"file": MultipartFile("audio.wav", b"RIFF", "audio/wav")},
            boundary="B",
        )
        assert content_type == "multipart/form-data; boundary=B"
        assert body == (
            b'--B\r\nContent-Disposition: form-data; name="model"\r\n\r\nwhisper-1\r\n'
            b'--B\r\nContent-Disposition: form-data; name="file"; filename="audio.wav"\r\n'
            b"Content-Type: audio/wav\r\n\r\nRIFF\r\n--B--\r\n"
        )

    def test_urllib_client_posts_the_encoded_body(self, monkeypatch):
        client = UrllibHttpClient()
        sent = {}

        def fake_open(req):
            sent["req"] = req
            return b'{"text": "ok"}'

        monkeypatch.setattr(client, "_open", fake_open)
        out = client.post_multipart(
            "http://x/v1/audio/transcriptions",
            {"model": "m"},
            {"file": MultipartFile("a.wav", b"data", "audio/wav")},
            headers={"Authorization": "Bearer k"},
        )
        req = sent["req"]
        assert out == {"text": "ok"}
        assert req.get_method() == "POST"
        assert req.headers["Content-type"].startswith("multipart/form-data; boundary=")
        assert req.headers["Authorization"] == "Bearer k"
        assert b'filename="a.wav"' in req.data and b"data" in req.data


class TestOpenAICompatibleSTT:
    def test_posts_multipart_with_model_language_and_the_audio(self):
        http = FakeHttpClient(json={"text": " Hello there. "})
        provider = OpenAICompatibleSTT.from_config(
            {"provider": "openai", "api_key": "k", "model": "whisper-1"}, http
        )

        result = provider.transcribe(b"RIFF....", mime="audio/wav", language="en")

        method, url, body, headers = http.calls[0]
        assert method == "post_multipart"
        assert url == "https://api.openai.com/v1/audio/transcriptions"
        assert body["fields"] == {
            "model": "whisper-1",
            "response_format": "json",
            "language": "en",
        }
        part = body["files"]["file"]
        assert (part.filename, part.data, part.content_type) == (
            "audio.wav",
            b"RIFF....",
            "audio/wav",
        )
        assert headers == {"Authorization": "Bearer k"}
        assert result == Transcript(" Hello there. ", None, "en")

    def test_language_is_left_out_when_not_given(self):
        http = FakeHttpClient(json={"text": "x"})
        OpenAICompatibleSTT("k", "https://h/v1", http=http).transcribe(b"a")
        assert "language" not in http.calls[0][2]["fields"]

    def test_a_server_reported_confidence_is_kept(self):
        http = FakeHttpClient(json={"text": "x", "confidence": 0.82, "language": "vi"})
        result = OpenAICompatibleSTT("k", "https://h/v1", http=http).transcribe(b"a")
        assert (result.confidence, result.language) == (0.82, "vi")

    def test_requires_a_key(self):
        with pytest.raises(ProviderError, match="api_key"):
            OpenAICompatibleSTT.from_config({"provider": "openai"})

    def test_self_hosted_without_a_base_url_says_how_to_fix_it(self):
        provider = OpenAICompatibleSTT.from_config(
            {"provider": "openai_compatible", "api_key": "k"}, FakeHttpClient()
        )
        with pytest.raises(ProviderError, match="no Base URL"):
            provider.transcribe(b"a")

    def test_a_server_refusal_is_reported_in_its_own_words(self):
        class Refusing(FakeHttpClient):
            def post_multipart(self, url, fields, files, *, headers=None):
                raise ProviderError(
                    "HTTP 400 from http://127.0.0.1:1/v1/audio/transcriptions: "
                    '{"error": {"message": "model.bin does not match its pinned digest"}}',
                    status_code=400,
                )

        provider = OpenAICompatibleSTT("k", "https://h/v1", http=Refusing())
        with pytest.raises(ProviderError) as caught:
            provider.transcribe(b"a")
        assert str(caught.value) == "model.bin does not match its pinned digest"
        assert caught.value.status_code == 400

    def test_an_error_without_a_json_body_is_kept_verbatim(self):
        class Down(FakeHttpClient):
            def post_multipart(self, url, fields, files, *, headers=None):
                raise ProviderError("Network error calling http://h: refused")

        with pytest.raises(ProviderError, match="Network error calling"):
            OpenAICompatibleSTT("k", "https://h/v1", http=Down()).transcribe(b"a")

    def test_a_reply_without_text_is_an_error(self):
        http = FakeHttpClient(json={"error": "nope"})
        with pytest.raises(ProviderError, match="without a transcript"):
            OpenAICompatibleSTT("k", "https://h/v1", http=http).transcribe(b"a")

    def test_empty_audio_is_refused_before_any_request(self):
        http = FakeHttpClient()
        with pytest.raises(ProviderError, match="no recorded audio"):
            OpenAICompatibleSTT("k", "https://h/v1", http=http).transcribe(b"")
        assert http.calls == []

    @pytest.mark.parametrize("detailed", [False, True])
    def test_a_reply_from_another_model_is_refused_not_shown(self, detailed):
        """whisper-small.en picked, the server answered with the model it serves: say so
        instead of showing that model's transcript for the pick."""
        http = FakeHttpClient(
            json={"text": "capital B.", "model": "whisper-large-v3-turbo"}
        )
        provider = OpenAICompatibleSTT(
            "k", "https://h/v1", model="whisper-small.en", http=http
        )
        transcribe = provider.transcribe_detailed if detailed else provider.transcribe
        with pytest.raises(ProviderError) as caught:
            transcribe(b"RIFF")
        assert str(caught.value) == (
            "This server isn't serving whisper-small.en (it serves "
            "whisper-large-v3-turbo). Save whisper-small.en as your choice in AI settings "
            "to ask the server to load it, or pick a model it serves."
        )
        assert len(http.calls) == 1  # not asked again without word timing

    @pytest.mark.parametrize(
        "reply", [{}, {"model": ""}, {"model": "whisper-small.en"}]
    )
    def test_a_reply_from_the_model_asked_for_or_naming_none_is_kept(self, reply):
        http = FakeHttpClient(json={"text": "B.", **reply})
        provider = OpenAICompatibleSTT(
            "k", "https://h/v1", model="whisper-small.en", http=http
        )
        assert provider.transcribe_detailed(b"RIFF").model == "whisper-small.en"


class TestFasterWhisperSTT:
    def test_needs_no_key_and_defaults_to_small_en_on_cpu_int8(self, tmp_path):
        provider = FasterWhisperSTT(sidecar=_sidecar(tmp_path))
        assert provider.requires_api is False
        provider.transcribe(b"RIFF")
        fields = provider._sidecar.http.calls[0][2]["fields"]
        assert fields["model"] == "small.en"
        assert (fields["device"], fields["compute_type"]) == ("cpu", "int8")

    def test_sends_a_model_name_never_a_repo_revision_or_path(self, tmp_path):
        sidecar = _sidecar(tmp_path)
        provider = FasterWhisperSTT(model="base.en", sidecar=sidecar)

        result = provider.transcribe(b"RIFF", language="en")

        _method, url, body, _headers = sidecar.http.calls[0]
        assert url == "http://127.0.0.1:4321/v1/audio/transcriptions"
        assert body["fields"] == {
            "model": "base.en",
            "response_format": "json",
            "language": "en",
            "device": "cpu",
            "compute_type": "int8",
        }
        assert result.text == "hello" and result.confidence == 0.9

    def test_checks_the_runtime_before_starting_anything(self, tmp_path):
        sidecar = _sidecar(tmp_path, installed=False)
        provider = FasterWhisperSTT(sidecar=sidecar)

        with pytest.raises(ProviderError, match="isn't installed"):
            provider.transcribe(b"RIFF")

        assert sidecar.manager.calls == ["require:speech"]
        assert sidecar.http.calls == []

    def test_an_unknown_size_fails_before_the_server_starts(self, tmp_path):
        sidecar = _sidecar(tmp_path)
        with pytest.raises(ProviderError, match="Unknown local speech model 'huge'"):
            FasterWhisperSTT(model="huge", sidecar=sidecar).transcribe(b"RIFF")
        assert sidecar.manager.calls == []

    def test_pending_download_names_the_model_until_it_is_verified(self, tmp_path):
        provider = FasterWhisperSTT(model="tiny", sidecar=_sidecar(tmp_path))
        assert provider.pending_download() == "the speech model tiny (~78 MB)"

        _mark_verified(tmp_path, "tiny")

        assert provider.pending_download() == ""

    def test_from_config_reads_its_subsection(self):
        provider = FasterWhisperSTT.from_config(
            {"model": "medium", "device": "cuda", "compute_type": "float16"}
        )
        assert (provider._model, provider._device, provider._compute_type) == (
            "medium",
            "cuda",
            "float16",
        )

    def test_the_runtime_spec_starts_the_isolated_server_with_both_watchdogs(self):
        assert (SPEC.name, SPEC.section, SPEC.mode) == ("speech", "stt", "server")
        assert SPEC.server_argv[:3] == ("{python}", "-I", str(SERVER_SCRIPT))
        assert "--exit-with-stdin" in SPEC.server_argv
        assert "--idle-exit" in SPEC.server_argv
        assert "huggingface_hub<3" in SPEC.pip_packages
        assert SERVER_SCRIPT.is_file()


class TestModelTable:
    def test_offered_sizes(self):
        assert local_model_names() == (
            "tiny",
            "tiny.en",
            "base",
            "base.en",
            "small",
            "small.en",
            "medium",
            "medium.en",
            "large-v3",
        )

    def test_sizes_are_read_from_the_server_pins(self):
        assert local_model_size_mb("small.en") == 486
        assert local_model_size_mb("nope") == 0


class TestLocalEmbedder:
    def test_posts_the_texts_with_the_pin_and_orders_the_vectors(self, tmp_path):
        http = FakeHttpClient(
            json={
                "data": [
                    {"index": 1, "embedding": [0.0, 1.0]},
                    {"index": 0, "embedding": [1.0, 0.0]},
                ]
            }
        )
        embedder = LocalEmbedder(_sidecar(tmp_path, http=http))

        vectors = embedder.embed(["a", "b"])

        method, url, payload, _ = http.calls[0]
        assert (method, url) == ("post_json", "http://127.0.0.1:4321/v1/embeddings")
        assert payload == {"input": ["a", "b"]}
        assert vectors == [[1.0, 0.0], [0.0, 1.0]]

    def test_pending_download_until_the_model_is_verified(self, tmp_path):
        embedder = LocalEmbedder(_sidecar(tmp_path))
        assert embedder.pending_download() == "the similarity model (~91 MB)"
        _mark_verified(tmp_path, speech_server.EMBEDDING_NAME)
        assert embedder.pending_download() == ""

    def test_a_server_refusal_names_the_file(self, tmp_path):
        class Refusing(FakeHttpClient):
            def post_json(self, url, payload, *, headers=None):
                raise ProviderError(
                    'HTTP 502 from http://x: {"error": {"message": "onnx/model.onnx of '
                    'the embedding model did not match"}}',
                    status_code=502,
                )

        with pytest.raises(ProviderError) as caught:
            LocalEmbedder(_sidecar(tmp_path, http=Refusing())).embed(["a"])
        assert (
            str(caught.value) == "onnx/model.onnx of the embedding model did not match"
        )

    def test_a_short_reply_is_an_error(self, tmp_path):
        http = FakeHttpClient(json={"data": []})
        with pytest.raises(ProviderError, match="no vectors"):
            LocalEmbedder(_sidecar(tmp_path, http=http)).embed(["a"])

    def test_nothing_to_embed_makes_no_request(self, tmp_path):
        http = FakeHttpClient()
        assert LocalEmbedder(_sidecar(tmp_path, http=http)).embed([]) == []
        assert http.calls == []


class TestHubSTT:
    def test_builds_the_named_provider_with_a_model_override(self, config_repo):
        hub = ProviderHub(config=config_repo)
        provider = hub.stt(provider="faster_whisper", model="tiny.en")
        assert isinstance(provider, FasterWhisperSTT)
        assert provider._model == "tiny.en"

    def test_unpinned_builds_the_configured_provider(self, config_repo):
        assert config_repo.stt_settings().provider == "faster_whisper"
        assert isinstance(ProviderHub(config=config_repo).stt(), FasterWhisperSTT)

    def test_a_remote_provider_gets_its_subsection(self, config_repo):
        config_repo.update_section(
            "stt", {"openai_compatible": {"api_key": "k", "base_url": "https://g/v1"}}
        )
        provider = ProviderHub(config=config_repo).stt(provider="openai_compatible")
        assert provider._base_url == "https://g/v1"

    def test_a_secret_reference_is_resolved(self, config_repo):
        secrets = config_repo._secrets
        ref = secrets.store_value("stt.openai.api_key", "sk-real")
        config_repo.update_section("stt", {"openai": {"api_key": ref}})
        provider = ProviderHub(config=config_repo).stt(provider="openai")
        assert provider._api_key == "sk-real"

    def test_an_endpoint_of_the_users_own_can_be_the_default(self, config_repo):
        endpoint = config_repo.add_custom_provider("llm", "infer")
        config_repo.set_provider_fields(
            "llm", endpoint, [("base_url", "text", "http://infer.example/v1")]
        )
        config_repo.set_active_stt(endpoint, model="whisper-large-v3")

        provider = ProviderHub(config=config_repo).stt()

        assert isinstance(provider, OpenAICompatibleSTT)
        assert provider._base_url == "http://infer.example/v1"
        assert provider._model == "whisper-large-v3"
        assert config_repo.stt_settings().default_model() == "whisper-large-v3"

    def test_another_endpoint_does_not_inherit_the_first_ones_model(self, config_repo):
        first = config_repo.add_custom_provider("llm", "one")
        second = config_repo.add_custom_provider("llm", "two")
        config_repo.set_active_stt(first, model="whisper-large-v3")
        config_repo.set_active_stt(second)

        assert config_repo.stt_settings().endpoint_model == ""

    def test_a_removed_endpoint_cannot_be_made_the_default(self, config_repo):
        with pytest.raises(ValueError):
            config_repo.set_active_stt("custom:gone", model="x")
        assert config_repo.stt_settings().provider == "faster_whisper"

    def test_the_stt_section_is_written_to_providers_toml(self, config_repo):
        # Never to the synced features file: the subsections hold API keys.
        assert config_repo._file_for("stt") == "providers.toml"


class TestHubExtras:
    def test_embedder_is_the_local_runtimes(self, config_repo):
        assert isinstance(ProviderHub(config=config_repo).embedder(), LocalEmbedder)


class TestProviderSections:
    def test_one_constant_names_every_provider_section(self):
        from omnia.core.config.models import PROVIDER_SECTIONS
        from omnia.gui.sync.pull import apply
        from omnia.gui.sync.sharing import collect, export

        assert {"llm", "tts", "stt", "embeddings"} == PROVIDER_SECTIONS
        for never in (collect._NEVER_OFFERED, export._NEVER_SENT, apply._NEVER_APPLIED):
            assert never >= PROVIDER_SECTIONS

    def test_an_stt_key_is_stored_as_a_secret_reference(self, config_repo):
        config_repo.set_provider_fields(
            "stt", "openai", [("api_key", "secret", "sk-test")]
        )
        stored = config_repo._loader.read_file("providers.toml")["stt"]["openai"]
        assert stored["api_key"] == "secret:stt.openai.api_key"
        assert config_repo.stt_settings().openai.api_key == "sk-test"

    def test_a_single_stt_field_can_be_written(self, config_repo):
        config_repo.set_provider_secret("stt", "faster_whisper", "model", "tiny")
        assert config_repo.stt_settings().faster_whisper.model == "tiny"
