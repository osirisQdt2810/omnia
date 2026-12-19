"""``InferStreamingSTT``: one utterance at a time on the endpoint's model, its start frame named
for the model, language and rate; feed, finish and cancel go to the open utterance; its
languages come from the endpoint."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from omnia.core.intelligence.providers.infer.streaming import (
    InferStreamingSTT,
    StreamSupport,
)
from omnia.core.intelligence.providers.stt import StreamListener

_CONFIG = {
    "base_url": "http://127.0.0.1:8771/v1",
    "api_key": "tok",
    "model": "parakeet-tdt-0.6b-v2",
    "mode": "gpu",
}
_LISTENER = StreamListener(lambda text: None, lambda t: None, lambda e: None)


class _Utterance:
    made: list[_Utterance] = []

    def __init__(self, open_stream, model, listener) -> None:
        self.open_stream, self.model, self.listener = open_stream, model, listener
        self.calls: list[Any] = []
        self.over = False
        _Utterance.made.append(self)

    def begin(self) -> None:
        self.calls.append("begin")

    def feed(self, pcm) -> None:
        self.calls.append(pcm)

    def finish(self) -> None:
        self.calls.append("finish")

    def cancel(self) -> None:
        self.calls.append("cancel")


class _Factory:
    def __init__(self) -> None:
        self.configs: list[dict] = []
        self.starts: list[Any] = []

    def client(self, config):
        self.configs.append(dict(config))
        factory = self

        class _Client:
            def stream_transcription(self, start):
                factory.starts.append(start)
                return "stream"

            def model(self, model_id):
                return SimpleNamespace(
                    capabilities=("stream",), stream_languages=("en",)
                )

        return _Client()


@pytest.fixture(autouse=True)
def _reset():
    _Utterance.made.clear()
    StreamSupport.forget()
    yield
    StreamSupport.forget()


def test_an_utterance_opens_on_the_model_with_its_language_and_rate():
    factory = _Factory()
    provider = InferStreamingSTT(_CONFIG, factory, utterance=_Utterance)

    provider.start(48000, "en", _LISTENER)
    provider.feed(b"\x00\x00")
    provider.finish()
    (utterance,) = _Utterance.made

    assert utterance.calls == ["begin", b"\x00\x00", "finish"]
    assert utterance.model == "parakeet-tdt-0.6b-v2" and utterance.listener is _LISTENER
    assert utterance.open_stream() == "stream"
    (start,) = factory.starts
    assert (start.model, start.language, start.sample_rate) == (
        "parakeet-tdt-0.6b-v2",
        "en",
        48000,
    )
    assert factory.configs[0]["mode"] == "gpu"


def test_one_utterance_at_a_time_and_cancel_frees_the_provider():
    provider = InferStreamingSTT(_CONFIG, _Factory(), utterance=_Utterance)
    provider.start(16000, "", _LISTENER)
    with pytest.raises(RuntimeError, match="already open"):
        provider.start(16000, "", _LISTENER)
    provider.cancel()
    provider.start(16000, "", _LISTENER)
    assert _Utterance.made[0].calls[-1] == "cancel" and len(_Utterance.made) == 2


def test_its_languages_are_the_endpoint_s_and_remembered():
    provider = InferStreamingSTT(_CONFIG, _Factory(), utterance=_Utterance)
    assert provider.known_languages() is None
    assert provider.languages() == ("en",)
    assert provider.known_languages() == ("en",)
    assert InferStreamingSTT({**_CONFIG, "model": ""}, _Factory()).languages() == ()


def test_feed_and_finish_without_an_utterance_do_nothing():
    provider = InferStreamingSTT(_CONFIG, _Factory(), utterance=_Utterance)
    provider.feed(b"x")
    provider.finish()
    provider.cancel()
    assert _Utterance.made == []
