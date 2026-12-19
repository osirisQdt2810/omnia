"""``LiveUtterance``: audio queued before the stream opens is sent in order, events become the
listener's callbacks, finish asks for the final, a failure reaches ``on_error`` once in the
learner's words, and cancel ends it silently. Threads run inline (``spawn`` calls at once).
"""

from __future__ import annotations

from typing import Any

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client import (
    InferError,
    StreamEvent,
    StreamEventType,
)
from omnia.core.intelligence.providers.infer.streaming import LiveUtterance
from omnia.core.intelligence.providers.stt import StreamListener


class _Stream:
    def __init__(self, events: list[Any]) -> None:
        self.events_left = events
        self.sent: list[Any] = []
        self.cancelled = 0
        self.closed = 0

    def send_audio(self, pcm: bytes) -> None:
        self.sent.append(pcm)

    def finish(self) -> None:
        self.sent.append("finish")

    def cancel(self) -> None:
        self.cancelled += 1

    def close(self) -> None:
        self.closed += 1

    def events(self):
        for event in self.events_left:
            if isinstance(event, Exception):
                raise event
            yield event


class _Heard:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    def listener(self) -> StreamListener:
        return StreamListener(
            on_partial=lambda text: self.calls.append(("partial", text)),
            on_final=lambda transcript: self.calls.append(("final", transcript.text)),
            on_error=lambda exc: self.calls.append(("error", str(exc))),
            on_endpoint=lambda: self.calls.append(("endpoint", None)),
            on_ready=lambda: self.calls.append(("ready", None)),
        )


def _later(spawned: list) -> Any:
    """A spawn that keeps each thread's work for the test to run when it chooses."""
    return lambda work, name: spawned.append((name, work))


def test_audio_before_the_socket_is_kept_and_events_reach_the_listener():
    heard, spawned = _Heard(), []
    stream = _Stream(
        [
            StreamEvent(StreamEventType.READY),
            StreamEvent(StreamEventType.PARTIAL, text="how do"),
            StreamEvent(StreamEventType.ENDPOINT),
            StreamEvent(StreamEventType.FINAL, text="How do I?", language="en"),
        ]
    )
    utterance = LiveUtterance(
        lambda: stream, "m", heard.listener(), spawn=_later(spawned)
    )
    utterance.begin()
    utterance.feed(b"\x01\x00")
    utterance.feed(b"")
    utterance.feed(b"\x02\x00")
    utterance.finish()

    spawned.pop(0)[1]()  # the sender: opens, then sends what waits
    reader = spawned.pop(0)
    reader[1]()

    assert reader[0] == "omnia-live-stt-read"
    assert stream.sent == [b"\x01\x00", b"\x02\x00", "finish"]
    assert heard.calls == [
        ("ready", None),
        ("partial", "how do"),
        ("endpoint", None),
        ("final", "How do I?"),
    ]
    assert utterance.over


@pytest.mark.parametrize(
    "exc, words",
    [
        (
            InferError(400, "language_unsupported", "x"),
            "does not transcribe this language live",
        ),
        (InferError(404, "not_found", "x"), "update it to 1.5"),
        (
            InferError(400, "bad_request", "the model 'w' cannot transcribe live"),
            "cannot transcribe live",
        ),
        (OSError("refused"), "refused"),
    ],
)
def test_a_stream_that_cannot_open_is_one_error_in_the_learner_s_words(exc, words):
    heard, spawned = _Heard(), []

    def fail() -> Any:
        raise exc

    utterance = LiveUtterance(fail, "m", heard.listener(), spawn=_later(spawned))
    utterance.begin()
    spawned.pop(0)[1]()

    assert len(heard.calls) == 1 and heard.calls[0][0] == "error"
    assert words in heard.calls[0][1] and utterance.over


def test_an_error_event_mid_stream_is_reported_once_and_closes():
    heard, spawned = _Heard(), []
    stream = _Stream(
        [
            StreamEvent(StreamEventType.PARTIAL, text="hi"),
            InferError(503, "engine_busy", "busy"),
        ]
    )
    utterance = LiveUtterance(
        lambda: stream, "m", heard.listener(), spawn=_later(spawned)
    )
    utterance.begin()
    utterance.finish()
    spawned.pop(0)[1]()
    spawned.pop(0)[1]()

    assert [c[0] for c in heard.calls] == ["partial", "error"] and stream.closed == 1


def test_a_stream_that_ends_without_its_final_says_so():
    heard, spawned = _Heard(), []
    utterance = LiveUtterance(
        lambda: _Stream([]), "m", heard.listener(), spawn=_later(spawned)
    )
    utterance.begin()
    utterance.finish()
    spawned.pop(0)[1]()
    spawned.pop(0)[1]()
    assert heard.calls == [
        ("error", "The live transcription ended before its final pass.")
    ]


def test_cancel_before_the_socket_opens_closes_it_and_reports_nothing():
    heard, spawned = _Heard(), []
    stream = _Stream([StreamEvent(StreamEventType.FINAL, text="late")])
    utterance = LiveUtterance(
        lambda: stream, "m", heard.listener(), spawn=_later(spawned)
    )
    utterance.begin()
    utterance.cancel()
    spawned.pop(0)[1]()

    assert stream.cancelled == 1 and spawned == [] and heard.calls == []


def test_readable_keeps_a_provider_error_and_wraps_anything_else():
    error = ProviderError("as said")
    assert LiveUtterance.readable(error, "m") is error
    assert str(LiveUtterance.readable(RuntimeError("boom"), "m")) == "boom"
