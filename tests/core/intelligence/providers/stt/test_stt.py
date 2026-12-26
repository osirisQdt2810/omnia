"""Speech-to-text providers: registration pins and request shape.

HTTP is the conftest fake: nothing here reaches the network. Every engine that used to run
locally (faster_whisper) moved into omnia-infer (§5.1); a stored choice naming it is translated
by :class:`~omnia.core.intelligence.providers.infer.legacy_choices.LegacyChoiceTranslator` (its own tests).
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers import ProviderHub
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt import (
    STT_REGISTRY,
    STTProvider,
    Transcript,
    available_keyless_stt_providers,
    available_stt_providers_requiring_api,
)
from omnia.core.intelligence.providers.stt.openai_compatible.api import (
    OpenAICompatibleSTT,
)
from omnia.core.system.network.transport import (
    MultipartFile,
    UrllibHttpClient,
    encode_multipart,
)
from tests.conftest import FakeHttpClient

# Typed out by hand: a registered name is a persisted config value ([stt.<name>]), so a rename
# is a migration and must show up as a failing diff here, not pass a derived check.


class TestRegistration:
    def test_every_provider_requires_an_api_key(self):
        # Every speech-to-text engine is reached over the network (ADR-071): there is no more
        # keyless/offline provider — the local engine moved into omnia-infer.
        assert available_keyless_stt_providers() == []
        assert set(available_stt_providers_requiring_api()) == {
            "openai",
            "openai_compatible",
            "groq",
        }

    def test_from_config_is_defined_on_each_class(self):
        for cls in STT_REGISTRY.classes():
            assert "from_config" in vars(cls), cls.__name__

    def test_openai_family_shares_one_class(self):
        assert STT_REGISTRY["openai"] is OpenAICompatibleSTT
        assert STT_REGISTRY["openai_compatible"] is OpenAICompatibleSTT
        assert STT_REGISTRY["groq"] is OpenAICompatibleSTT

    def test_an_unknown_provider_fails_loudly(self):
        with pytest.raises(ProviderError, match="Unknown STT provider"):
            STT_REGISTRY.create({"provider": "nope"})

    def test_a_config_naming_no_provider_never_runs_the_deleted_local_engine(self):
        # D5: no default; the 0.5 local engine is gone (§5.1).
        with pytest.raises(ProviderError) as raised:
            STT_REGISTRY.create({})

        assert "faster_whisper" not in str(raised.value).split(";")[0]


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


class TestThePromptDefault:
    def test_an_engine_that_takes_no_prompt_is_itself_unchanged(self):
        class _NoPrompt(STTProvider):
            name = "no_prompt"

            def transcribe(self, audio, *, mime="audio/wav", language=""):
                return Transcript("x")

        provider = _NoPrompt()

        assert provider.with_prompt("Expected word: surf.") is provider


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
            # One guess: a stuck Whisper otherwise tries again for 8 to 10 s.
            "temperature": "0",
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

    @pytest.mark.parametrize("mode", ["cpu", "gpu"])
    def test_an_endpoints_mode_goes_in_its_header_never_the_form(self, mode):
        http = FakeHttpClient(json={"text": "x"})
        provider = OpenAICompatibleSTT.from_config(
            {
                "provider": "openai_compatible",
                "base_url": "http://gpu/v1",
                "api_key": "k",
                "model": "whisper-small.en",
                "mode": mode,
            },
            http,
        )

        provider.transcribe(b"RIFF")

        _method, _url, body, headers = http.calls[0]
        assert headers == {"Authorization": "Bearer k", "X-Omnia-Mode": mode}
        assert body["fields"]["model"] == "whisper-small.en"

    def test_groq_posts_to_its_own_base_url(self):
        http = FakeHttpClient(json={"text": "x"})
        provider = OpenAICompatibleSTT.from_config(
            {"provider": "groq", "api_key": "k", "model": "whisper-large-v3-turbo"},
            http,
        )
        provider.transcribe(b"a")
        assert http.calls[0][1] == "https://api.groq.com/openai/v1/audio/transcriptions"

    def test_language_is_left_out_when_not_given(self):
        http = FakeHttpClient(json={"text": "x"})
        OpenAICompatibleSTT("k", "https://h/v1", http=http).transcribe(b"a")
        assert "language" not in http.calls[0][2]["fields"]

    def test_a_prompt_goes_as_the_prompt_form_field(self):
        http = FakeHttpClient(json={"text": "Surf."})
        provider = OpenAICompatibleSTT("k", "https://h/v1", http=http)

        provider.with_prompt(" Expected word: surf. ").transcribe(b"a")

        upload = next(call for call in http.calls if call[0] == "post_multipart")
        assert upload[2]["fields"]["prompt"] == "Expected word: surf."

    def test_a_prompted_copy_leaves_the_provider_it_came_from_unprompted(self):
        http = FakeHttpClient(json={"text": "x"})
        provider = OpenAICompatibleSTT("k", "https://h/v1", http=http)

        provider.with_prompt("Expected word: surf.")
        provider.transcribe(b"a")
        provider.with_prompt("").transcribe(b"a")

        assert all("prompt" not in call[2]["fields"] for call in http.calls)

    def test_the_word_timestamps_request_carries_the_prompt_too(self):
        http = FakeHttpClient(json={"text": "Surf.", "words": []})
        provider = OpenAICompatibleSTT("k", "https://h/v1", http=http)

        provider.with_prompt("Expected word: surf.").transcribe_detailed(b"a")

        fields = next(c for c in http.calls if c[0] == "post_multipart")[2]["fields"]
        assert (fields["prompt"], fields["response_format"]) == (
            "Expected word: surf.",
            "verbose_json",
        )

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
            "This server answered with whisper-large-v3-turbo instead of whisper-small.en. "
            "Pick a model it has installed, or install whisper-small.en on its card in AI "
            "settings → 🔑 Keys."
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


class TestHubSTT:
    def test_unpinned_default_is_unset_on_a_fresh_install(self, config_repo):
        # D5/ADR-075: no implicit provider until the learner chooses one; the error says
        # where to choose it.
        assert config_repo.stt_settings().provider == ""
        with pytest.raises(ProviderError, match="AI settings → Speech\\."):
            ProviderHub(config=config_repo).stt()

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
        assert config_repo.stt_settings().provider == ""

    def test_the_stt_section_is_written_to_providers_toml(self, config_repo):
        # Never to the synced features file: the subsections hold API keys.
        assert config_repo._file_for("stt") == "providers.toml"


class TestProviderSections:
    def test_one_constant_names_every_provider_section(self):
        from omnia.core.components.config.models import PROVIDER_SECTIONS
        from omnia.gui.shell.sync.pull import apply
        from omnia.gui.shell.sync.sharing import collect, export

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
