"""``InferTTSProvider``: ``/v1/audio/speech`` and ``/v1/audio/voices``, HTTP mocked through
``Transport`` (recorded 0.6 bodies)."""

from __future__ import annotations

import json

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.providers.infer.client_factory import InferClientFactory
from omnia.core.providers.infer.tts import InferTTSProvider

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
        transport = fake_transport([(200, b"MP3-BYTES")])
        audio = _provider(transport).synthesize("hello", voice="af_heart")

        assert audio == b"MP3-BYTES"
        method, url, body = transport.calls[0]
        sent = json.loads(body)
        assert (method, url) == ("POST", "http://127.0.0.1:8771/v1/audio/speech")
        assert sent == {
            "model": "kokoro-82m",
            "input": "hello",
            "voice": "af_heart",
            "response_format": "mp3",
            "speed": 1.0,
        }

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
