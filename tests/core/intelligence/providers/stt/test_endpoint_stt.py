"""An endpoint of the user's own asked for speech: it speaks the OpenAI protocol (no network)."""

from __future__ import annotations

from omnia.core.intelligence.providers import ProviderHub
from omnia.core.intelligence.providers.stt.openai_compatible.api import (
    OpenAICompatibleSTT,
)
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
        stt = _with_endpoint(config_repo, key="").stt(
            provider="custom:infer", model="whisper-small.en"
        )
        assert isinstance(stt, OpenAICompatibleSTT)

    def test_a_removed_endpoint_is_reported_unknown(self, config_repo):
        import pytest

        from omnia.core.intelligence.providers.errors import ProviderError

        hub = ProviderHub(config=config_repo)
        with pytest.raises(ProviderError, match="custom:gone"):
            hub.stt(provider="custom:gone")


class _Waker:
    def __init__(self) -> None:
        self.wakes = 0

    def wake(self) -> None:
        self.wakes += 1


def _served(config_repo, runtime: str = "omnia_infer", stt_model: str = "") -> None:
    config_repo.add_custom_provider("llm", "omnia-infer (local)")
    config_repo.set_provider_fields(
        "llm",
        "custom:omnia-infer (local)",
        [
            ("base_url", "text", "http://127.0.0.1:8771/v1"),
            ("api_key", "secret", "k" * 43),
            ("stt_model", "text", stt_model),
            ("runtime", "text", runtime),
        ],
    )


class TestTheEndpointsSpeechModel:
    def test_the_endpoints_speech_model_is_used_unpinned(self, config_repo):
        _served(config_repo, runtime="", stt_model="whisper-small.en")
        hub = ProviderHub(config=config_repo, http=FakeHttpClient(json={"text": "B"}))

        stt = hub.stt(provider="custom:omnia-infer (local)")

        assert stt.model == "whisper-small.en"

    def test_a_pins_model_wins(self, config_repo):
        _served(config_repo, runtime="", stt_model="whisper-small.en")
        hub = ProviderHub(config=config_repo, http=FakeHttpClient(json={"text": "B"}))

        stt = hub.stt(provider="custom:omnia-infer (local)", model="whisper-base.en")

        assert stt.model == "whisper-base.en"

    def test_a_runtime_served_endpoint_is_woken_before_each_call(self, config_repo):
        from omnia.core.intelligence.providers.endpoints import RuntimeWakingSTTProvider
        from omnia.core.system.native_runtimes import wakers

        _served(config_repo, stt_model="whisper-small.en")
        waker = _Waker()
        wakers.register_runtime_waker("omnia_infer", waker)
        try:
            hub = ProviderHub(
                config=config_repo, http=FakeHttpClient(json={"text": "capital B."})
            )
            stt = hub.stt(provider="custom:omnia-infer (local)")

            assert isinstance(stt, RuntimeWakingSTTProvider)
            assert stt.transcribe(b"RIFF").text == "capital B."
            stt.transcribe_detailed(b"RIFF")
            assert waker.wakes == 2
            assert stt.model == "whisper-small.en"
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

    def test_an_omnia_llm_endpoint_wakes_through_its_old_name(self, config_repo):
        from omnia.core.system.native_runtimes import wakers

        _served(config_repo, runtime="omnia_llm", stt_model="whisper-small.en")
        waker = _Waker()
        wakers.register_runtime_waker("omnia_llm", waker)
        try:
            hub = ProviderHub(
                config=config_repo, http=FakeHttpClient(json={"text": "x"})
            )
            stt = hub.stt(provider="custom:omnia-infer (local)")
            stt.transcribe(b"RIFF")
        finally:
            wakers.unregister_runtime_waker("omnia_llm")

        assert waker.wakes == 1
        assert stt.model == "whisper-small.en"

    def test_the_old_label_still_reaches_a_renamed_endpoint(self, config_repo):
        _served(config_repo, runtime="", stt_model="whisper-small.en")
        config_repo.rename_custom_provider(
            "llm", "custom:omnia-infer (local)", "renamed"
        )
        hub = ProviderHub(config=config_repo, http=FakeHttpClient(json={"text": "x"}))

        stt = hub.stt(provider="custom:omnia-infer (local)")

        assert stt.model == "whisper-small.en"


class TestAnEndpointWithNoSpeechModel:
    """omnia-infer installs with no model: OpenAI's ``whisper-1`` must never stand in."""

    def test_it_says_where_to_pick_one_and_sends_nothing(self, config_repo):
        import pytest

        from omnia.core.intelligence.providers.errors import ProviderError

        _served(config_repo, runtime="")
        http = FakeHttpClient(json={"text": "x"})
        hub = ProviderHub(config=config_repo, http=http)

        with pytest.raises(ProviderError, match="its card → Speech model"):
            hub.stt(provider="custom:omnia-infer (local)")
        assert http.calls == []

    def test_a_pinned_model_is_used_all_the_same(self, config_repo):
        _served(config_repo, runtime="")
        hub = ProviderHub(config=config_repo, http=FakeHttpClient(json={"text": "x"}))

        stt = hub.stt(provider="custom:omnia-infer (local)", model="whisper-base.en")

        assert stt.model == "whisper-base.en"
