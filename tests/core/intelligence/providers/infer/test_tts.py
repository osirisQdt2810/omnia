"""``InferTTSProvider``: ``/v1/audio/speech`` and ``/v1/audio/voices``, HTTP mocked through
``Transport`` (recorded 0.6 bodies)."""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.tts import InferTTSProvider
from tests.conftest import REPO_ROOT
from tests.core.intelligence.providers.infer.fake_server import HEALTHY

#: What every omnia-infer TTS engine encodes without the optional ``av`` package (its
#: ``workers/tts/encoder.py``): the only formats a request may count on.
_ALWAYS_ENCODED = ("wav", "pcm")
_ENCODER = (
    REPO_ROOT
    / "3rdparty"
    / "omnia-infer"
    / "src"
    / "omnia_infer"
    / "workers"
    / "tts"
    / "encoder.py"
)

_CONFIG = {
    "base_url": "http://127.0.0.1:8771/v1",
    "api_key": "tok",
    "model": "kokoro-82m",
}


def _provider(transport, config=None):
    factory = InferClientFactory(transport=transport)
    return InferTTSProvider(config or _CONFIG, factory)


class TestSynthesize:
    def test_posts_the_model_text_and_voice(self, fake_transport):
        transport = fake_transport([(200, b"WAV-BYTES")])
        audio = _provider(transport).synthesize("hello", voice="af_heart")

        assert audio == b"WAV-BYTES"
        method, url, body = transport.calls[0]
        sent = json.loads(body)
        assert (method, url) == ("POST", "http://127.0.0.1:8771/v1/audio/speech")
        assert sent == {
            "model": "kokoro-82m",
            "input": "hello",
            "voice": "af_heart",
            "response_format": "wav",
            "speed": 1.0,
        }

    def test_it_asks_for_a_format_every_engine_encodes_and_stores_it_as_that(
        self, fake_transport
    ):
        transport = fake_transport([(200, b"WAV")])
        provider = _provider(transport)
        provider.synthesize("hi")

        sent = json.loads(transport.calls[0][2])["response_format"]
        assert sent in _ALWAYS_ENCODED
        assert provider.audio_ext == sent

    @pytest.mark.skipif(
        not _ENCODER.is_file(), reason="the omnia-infer submodule is absent"
    )
    def test_the_servers_encoder_needs_nothing_optional_for_it(self):
        source = _ENCODER.read_text(encoding="utf-8")

        assert 'if response_format in ("wav", "pcm"):' in source

    def test_a_non_normal_speed_is_sent(self, fake_transport):
        transport = fake_transport([(200, b"MP3")])
        _provider(transport).synthesize("hi", speed=1.5)

        sent = json.loads(transport.calls[0][2])
        assert sent["speed"] == 1.5

    def test_no_model_chosen_raises_before_any_request(self, fake_transport):
        transport = fake_transport([])
        with pytest.raises(ProviderError, match="Sound"):
            _provider(transport, {**_CONFIG, "model": ""}).synthesize("hi")
        assert transport.calls == []

    def test_a_server_error_becomes_a_provider_error(self, fake_transport):
        body = {
            "error": {"message": "disk full", "type": "disk_full", "code": "disk_full"}
        }
        transport = fake_transport([(507, body)])
        with pytest.raises(ProviderError, match="Not enough free disk space") as raised:
            _provider(transport).synthesize("hi")
        assert raised.value.args[0].vi.startswith("Không đủ dung lượng")


class TestInstalledModelsAndModes:
    @pytest.mark.parametrize("code", ["model_not_installed", "unknown_model"])
    def test_a_model_not_installed_says_where_to_install_it(self, fake_transport, code):
        body = {"error": {"message": "nope", "type": code, "code": code}}
        transport = fake_transport([(404, body)])

        with pytest.raises(ProviderError) as raised:
            _provider(transport).synthesize("hi")

        assert str(raised.value) == (
            "This endpoint has not installed kokoro-82m: install it in AI settings → "
            "🔑 Keys."
        )
        assert raised.value.args[0].vi.startswith("Endpoint này chưa cài kokoro-82m")

    def test_its_mode_goes_in_the_header_the_model_stays_bare(self, fake_transport):
        transport = fake_transport([(200, b"WAV")])

        _provider(transport, {**_CONFIG, "mode": "gpu"}).synthesize("hi")

        assert transport.headers[0]["X-Omnia-Mode"] == "gpu"
        assert json.loads(transport.calls[0][2])["model"] == "kokoro-82m"


class TestVoices:
    def test_reads_the_endpoints_own_voices(self, fake_transport):
        answer = {
            "model": "kokoro-82m",
            "voices": [
                {
                    "id": "af_heart",
                    "language": "en",
                    "gender": "Female",
                    "name": "Heart",
                }
            ],
        }
        transport = fake_transport([(200, answer)])
        voices = _provider(transport).voices()

        assert len(voices) == 1
        assert (voices[0].provider, voices[0].voice, voices[0].name) == (
            "infer",
            "af_heart",
            "Heart",
        )

    def test_no_model_chosen_gives_no_voices(self, fake_transport):
        transport = fake_transport([])
        assert _provider(transport, {**_CONFIG, "model": ""}).voices() == []
        assert transport.calls == []

    def test_an_unreachable_endpoint_gives_no_voices_rather_than_raising(
        self, fake_transport
    ):
        transport = fake_transport(
            [(502, {"error": {"message": "down", "type": "engine_error"}})]
        )
        assert _provider(transport).voices() == []


class TestVoiceLanguages:
    """The Auto-detect map groups voices by ISO 639-1 code (``lang_code``)."""

    @staticmethod
    def _model(language):
        return {
            "id": "kokoro-82m",
            "kind": "tts",
            "name": "Kokoro",
            "licence": "Apache-2.0",
            "size_mib": 330,
            "modes": {},
            "language": language,
        }

    def test_a_voice_with_no_language_speaks_its_models(self, fake_transport):
        voices = {"model": "kokoro-82m", "voices": [{"id": "af_heart", "language": ""}]}
        transport = fake_transport([(200, voices), HEALTHY, (200, self._model("en"))])

        (voice,) = _provider(transport).voices()

        assert (voice.language, voice.lang_code) == ("en", "en")
        assert transport.calls[1][1].endswith("/health")
        assert transport.calls[2][1].endswith("/admin/models/kokoro-82m")

    def test_an_older_server_is_never_asked_its_admin(self, fake_transport):
        voices = {"model": "kokoro-82m", "voices": [{"id": "af_heart", "language": ""}]}
        transport = fake_transport(
            [(200, voices), (200, {"ok": True, "version": "0.6.4"})]
        )

        (voice,) = _provider(transport).voices()

        assert voice.lang_code == ""
        assert not any("/admin/" in call[1] for call in transport.calls)

    def test_a_regional_code_is_its_iso_639_1_code(self, fake_transport):
        voices = {
            "model": "piper-vi",
            "voices": [{"id": "default", "language": "vi_VN"}],
        }
        transport = fake_transport([(200, voices)])

        (voice,) = _provider(transport, {**_CONFIG, "model": "piper-vi"}).voices()

        assert voice.lang_code == "vi"
        assert (
            len(transport.calls) == 1
        )  # every voice says its language: nothing more read

    @pytest.mark.parametrize(
        "given, code", [("en-US", "en"), ("vi_VN", "vi"), ("EN", "en"), ("", "")]
    )
    def test_iso_code(self, given, code):
        assert InferTTSProvider.iso_code(given) == code

    def test_a_model_that_cannot_be_read_leaves_the_language_empty(
        self, fake_transport
    ):
        voices = {"model": "kokoro-82m", "voices": [{"id": "af_heart", "language": ""}]}
        refused = {"error": {"message": "no", "type": "unauthorized"}}
        transport = fake_transport([(200, voices), HEALTHY, (401, refused)])

        (voice,) = _provider(transport).voices()

        assert voice.lang_code == "" and voice.label == "af_heart"
