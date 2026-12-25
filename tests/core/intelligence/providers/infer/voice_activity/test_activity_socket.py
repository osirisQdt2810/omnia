"""The frames of ``WebSocket /v1/audio/activity``, over the vendored client's socket."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.infer.client import InferError, WebSocket
from omnia.core.intelligence.providers.infer.voice_activity import ActivitySocket


class _Wire:
    def __init__(self, frames=()) -> None:
        self.frames = list(frames)
        self.texts: list = []
        self.closed = False

    def send_text(self, text: str) -> None:
        self.texts.append(json.loads(text))

    def close(self) -> None:
        self.closed = True

    def receive(self):
        if not self.frames:
            self.closed = True
            return SimpleNamespace(text="")
        return SimpleNamespace(text=self.frames.pop(0))


def test_it_opens_the_route_and_says_what_it_will_send(monkeypatch):
    wire, asked = _Wire(), []
    monkeypatch.setattr(
        WebSocket, "connect", staticmethod(lambda *args: asked.append(args) or wire)
    )

    ActivitySocket.open(
        "http://box:1", {"A": "b"}, model="m", sample_rate=48000, timeout=2.0
    )

    assert asked == [("http://box:1/v1/audio/activity", {"A": "b"}, 2.0)]
    assert wire.texts == [{"type": "start", "model": "m", "sample_rate": 48000}]


def test_its_events_are_read_until_it_closes():
    ready = {"type": "ready", "window_ms": 32}
    socket = ActivitySocket(_Wire([json.dumps(ready), "not json", "[1]"]))

    assert list(socket.events()) == [ready]


def test_an_error_frame_is_the_servers_refusal():
    frame = {"type": "error", "error": {"message": "no", "code": "model_not_installed"}}
    socket = ActivitySocket(_Wire([json.dumps(frame)]))

    with pytest.raises(InferError) as refused:
        list(socket.events())
    assert refused.value.code == "model_not_installed"
