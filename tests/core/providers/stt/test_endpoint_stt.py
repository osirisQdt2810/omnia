"""An endpoint of the user's own asked for speech: it speaks the OpenAI protocol (no network)."""

from __future__ import annotations

from omnia.core.providers import ProviderHub
from omnia.core.providers.stt.openai_compatible import OpenAICompatibleSTT
from tests.conftest import FakeHttpClient


def _with_endpoint(config_repo, key: str = "k") -> ProviderHub:
    config_repo.add_custom_provider("llm", "infer")
    fields = [("base_url", "text", "http://127.0.0.1:9/v1")]
    if key:
        fields.append(("api_key", "secret", key))
    config_repo.set_provider_fields("llm", "custom:infer", fields)
    return ProviderHub(config=config_repo, http=FakeHttpClient(json={"text": "hi"}))


class TestEndpointSpeech:
    def test_the_hub_lists_the_users_endpoints(self, config_repo):
        assert _with_endpoint(config_repo).endpoints() == ["custom:infer"]

    def test_an_endpoint_builds_an_openai_compatible_engine_with_its_address(
        self, config_repo
    ):
        stt = _with_endpoint(config_repo).stt(
            provider="custom:infer", model="whisper-large-v3"
        )
        assert isinstance(stt, OpenAICompatibleSTT)
        assert stt.model == "whisper-large-v3"
        stt.transcribe(b"RIFF")
        _method, url, _body, headers = stt._http.calls[0]
        assert url == "http://127.0.0.1:9/v1/audio/transcriptions"
        assert headers == {"Authorization": "Bearer k"}

    def test_an_endpoint_without_a_key_still_builds(self, config_repo):
        stt = _with_endpoint(config_repo, key="").stt(provider="custom:infer")
        assert isinstance(stt, OpenAICompatibleSTT)

    def test_a_removed_endpoint_is_reported_unknown(self, config_repo):
        import pytest

        from omnia.core.providers.errors import ProviderError

        hub = ProviderHub(config=config_repo)
        with pytest.raises(ProviderError, match="custom:gone"):
            hub.stt(provider="custom:gone")
