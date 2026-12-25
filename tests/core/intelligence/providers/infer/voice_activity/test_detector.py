"""An endpoint's voice-activity model: opened off its owner's thread, with the card's key."""

from __future__ import annotations

import json
import threading

from omnia.core.intelligence.providers.infer import InferSpeechDetector
from omnia.core.intelligence.providers.infer.client import WebSocket
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory

CONFIG = {
    "base_url": "http://box.example/v1",
    "api_key": "k",
    "model": "silero-vad",
    "mode": "cpu",
}


def test_it_opens_the_endpoint_with_its_key_model_and_mode(monkeypatch):
    woken, opened, done = [], [], threading.Event()
    factory = InferClientFactory()
    monkeypatch.setattr(factory, "wake", woken.append)

    def connect(base_url, headers, **start):
        opened.append((base_url, headers, start, threading.current_thread()))
        done.set()
        raise OSError("enough")

    track = InferSpeechDetector(CONFIG, factory, connect=connect).listen(48000)

    assert done.wait(5)
    base_url, headers, start, thread = opened[0]
    assert (base_url, headers["Authorization"]) == ("http://box.example", "Bearer k")
    assert "cpu" in headers.values()
    assert (start["model"], start["sample_rate"]) == ("silero-vad", 48000)
    assert thread is not threading.current_thread()
    assert woken == [CONFIG]
    track.close()


def test_with_no_endpoint_it_fails_with_where_to_get_one():
    track = InferSpeechDetector({}).listen(16000)

    for _ in range(1000):
        if track.failure:
            break
        threading.Event().wait(0.005)
    assert "Local models" in track.failure


class _Wire:
    """The vendored client's socket, up to its start frame."""

    def __init__(self) -> None:
        self.texts: list = []
        self.closed = False
        self.started = threading.Event()

    def send_text(self, text: str) -> None:
        self.texts.append(json.loads(text))
        self.started.set()

    def receive(self):
        raise OSError("enough")

    def close(self) -> None:
        self.closed = True


def test_it_asks_the_servers_own_route(monkeypatch):
    wire, asked = _Wire(), []
    monkeypatch.setattr(
        WebSocket, "connect", staticmethod(lambda *args: asked.append(args) or wire)
    )
    factory = InferClientFactory()
    monkeypatch.setattr(factory, "wake", lambda _config: None)

    track = InferSpeechDetector(CONFIG, factory).listen(48000)

    assert wire.started.wait(5)
    assert asked[0][0] == "http://box.example/v1/audio/activity"
    start = {"type": "start", "model": "silero-vad", "sample_rate": 48000}
    assert wire.texts == [start]
    track.close()
