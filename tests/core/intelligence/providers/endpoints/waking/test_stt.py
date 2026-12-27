"""The speech provider of a runtime-served endpoint: woken before each call, nothing else."""

from __future__ import annotations

import inspect

import pytest

from omnia.core.intelligence.providers.endpoints.waking.stt import (
    RuntimeWakingSTTProvider,
)
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import (
    DetailedTranscript,
    STTProvider,
    Transcript,
)


class _Inner(STTProvider):
    name = "inner"

    def __init__(self, prompt: str = "") -> None:
        self.calls: list[str] = []
        self.prompt = prompt

    def with_prompt(self, prompt: str) -> STTProvider:
        return _Inner(prompt)

    @property
    def model(self) -> str:
        return "whisper-small.en"

    def transcribe(self, audio, *, mime="audio/wav", language=""):
        self.calls.append("transcribe")
        return Transcript(text="B", confidence=0.96, language="en")

    def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
        self.calls.append("detailed")
        return DetailedTranscript(text="B", words=(), model=self.model)

    def pending_download(self) -> str:
        self.calls.append("pending")
        return ""


class _Waker:
    def __init__(self, refuse: bool = False) -> None:
        self.wakes = 0
        self.refuse = refuse

    def wake(self) -> None:
        self.wakes += 1
        if self.refuse:
            raise ProviderError("omnia-infer is stopped — press Restart")


class TestWaking:
    def test_each_transcription_wakes_first_and_reaches_the_inner_provider(self):
        inner, waker = _Inner(), _Waker()
        provider = RuntimeWakingSTTProvider(inner, waker)

        assert provider.transcribe(b"x").text == "B"
        assert provider.transcribe_detailed(b"x").model == "whisper-small.en"
        assert (waker.wakes, inner.calls) == (2, ["transcribe", "detailed"])

    def test_a_refused_wake_sends_nothing(self):
        inner = _Inner()
        provider = RuntimeWakingSTTProvider(inner, _Waker(refuse=True))

        with pytest.raises(ProviderError, match="press Restart"):
            provider.transcribe(b"x")
        assert inner.calls == []

    def test_asking_what_it_will_download_starts_nothing(self):
        waker = _Waker()

        RuntimeWakingSTTProvider(_Inner(), waker).pending_download()

        assert waker.wakes == 0

    def test_a_prompted_provider_is_the_inner_ones_still_woken_first(self):
        waker = _Waker()

        prompted = RuntimeWakingSTTProvider(_Inner(), waker).with_prompt("surf")

        assert isinstance(prompted, RuntimeWakingSTTProvider)
        assert prompted._inner.prompt == "surf"  # type: ignore[attr-defined]
        assert waker.wakes == 0
        prompted.transcribe(b"x")
        assert waker.wakes == 1

    def test_the_identity_is_the_inner_providers(self):
        provider = RuntimeWakingSTTProvider(_Inner(), _Waker())

        assert (provider.name, provider.model) == ("inner", "whisper-small.en")


class TestTheInterface:
    def test_every_public_method_is_forwarded_explicitly(self):
        public = {
            name
            for name, member in inspect.getmembers(STTProvider)
            if not name.startswith("_")
            and (inspect.isfunction(member) or isinstance(member, property))
            and name != "from_config"
        }

        missing = {
            name for name in public if name not in vars(RuntimeWakingSTTProvider)
        }

        assert missing == set()


class TestLoadingEarly:
    def test_the_runtime_is_woken_then_the_model(self):
        inner, waker = _Inner(), _Waker()
        inner.warm = lambda: inner.calls.append("warm")  # type: ignore[method-assign]

        RuntimeWakingSTTProvider(inner, waker).warm()

        assert (waker.wakes, inner.calls) == (1, ["warm"])

    def test_a_runtime_that_may_not_start_is_no_error(self):
        inner = _Inner()

        RuntimeWakingSTTProvider(inner, _Waker(refuse=True)).warm()

        assert inner.calls == []
