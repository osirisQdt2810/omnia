"""One listen's voice-activity stream: never in its owner's way, every failure one line."""

from __future__ import annotations

import queue
import threading

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client import ErrorCode, InferError
from omnia.core.intelligence.providers.infer.voice_activity import LiveTrack
from omnia.core.language.i18n import set_language

_WAIT = 5.0


class _Socket:
    """An activity socket whose events a test sends."""

    def __init__(self) -> None:
        self.sent: list[bytes] = []
        self.got = threading.Semaphore(0)
        self.closed = threading.Event()
        self._events: queue.Queue = queue.Queue()

    def send_audio(self, pcm16: bytes) -> None:
        self.sent.append(pcm16)
        self.got.release()

    def push(self, event) -> None:
        self._events.put(event)

    def close(self) -> None:
        self.closed.set()
        self._events.put(None)

    def events(self):
        while (event := self._events.get()) is not None:
            if isinstance(event, Exception):
                raise event
            yield event


def _until(condition) -> None:
    done = threading.Event()
    for _ in range(int(_WAIT / 0.005)):
        if condition():
            return
        done.wait(0.005)
    raise AssertionError("it never came")


class TestATrack:
    def test_what_was_fed_before_it_opened_is_sent_in_order(self):
        socket, opens = _Socket(), threading.Event()

        def connect():
            opens.wait(_WAIT)
            return socket

        track = LiveTrack(connect)
        track.begin()
        track.feed(b"aa")
        track.feed(b"bb")
        assert socket.sent == []

        opens.set()
        socket.got.acquire(timeout=_WAIT), socket.got.acquire(timeout=_WAIT)

        assert socket.sent == [b"aa", b"bb"]
        track.close()
        assert socket.closed.wait(_WAIT)

    def test_the_verdicts_grow_as_they_come(self):
        socket = _Socket()
        track = LiveTrack(lambda: socket)
        assert track.window_ms == 0
        track.begin()

        socket.push({"type": "ready", "window_ms": 32})
        socket.push({"type": "activity", "first": 0, "probabilities": [0.1, 0.9]})
        socket.push({"type": "activity", "first": 2, "probabilities": [0.8]})
        _until(lambda: len(track.probabilities) == 3)

        assert track.window_ms == 32 and list(track.probabilities) == [0.1, 0.9, 0.8]
        assert track.failure == ""
        track.close()

    def test_nothing_is_a_failure_after_its_owner_closed_it(self):
        socket = _Socket()
        track = LiveTrack(lambda: socket)
        track.begin()

        track.close()
        track.close()

        assert socket.closed.wait(_WAIT)
        track.feed(b"late")
        assert track.failure == "" and socket.sent == []

    def test_a_server_that_stops_in_the_middle_is_a_failure(self):
        socket = _Socket()
        track = LiveTrack(lambda: socket)
        track.begin()

        socket.push(None)

        _until(lambda: track.failure)
        assert "stopped" in track.failure

    def test_one_that_cannot_open_says_so(self):
        def connect():
            raise ConnectionRefusedError("no")

        track = LiveTrack(connect, spawn=lambda work, _name: work())
        track.begin()

        assert "does not answer" in track.failure


class TestReadable:
    @pytest.mark.parametrize(
        ("exc", "says"),
        [
            (ProviderError("set it up"), "set it up"),
            (TimeoutError(), "does not answer"),
            (InferError(409, ErrorCode.MODEL_NOT_INSTALLED, "x"), "not installed"),
            (InferError(503, ErrorCode.NOT_CONFIGURED, "x"), "not installed"),
            (InferError(403, ErrorCode.FORBIDDEN, "x"), "too old"),
            (InferError(404, ErrorCode.NOT_FOUND, "x"), "too old"),
        ],
    )
    def test_each_refusal_says_what_to_do(self, exc, says):
        set_language("en")

        assert says in LiveTrack.readable(exc)

    def test_any_other_refusal_is_omnias_words(self):
        said = LiveTrack.readable(InferError(503, ErrorCode.BUSY, "raw words"))

        assert said and "raw words" not in said
