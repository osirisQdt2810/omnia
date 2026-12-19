"""``StreamSupport``: a live model's languages from ``GET /v1/models/{id}``, remembered per
endpoint and model; none for a model without ``stream``; a failure not remembered."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.infer.streaming import StreamSupport


@pytest.fixture(autouse=True)
def _forget():
    StreamSupport.forget()
    yield
    StreamSupport.forget()


class _Client:
    def __init__(self, row=None, fail=None) -> None:
        self.row, self.fail, self.asked = row, fail, 0

    def model(self, model_id):
        self.asked += 1
        if self.fail:
            raise self.fail
        return self.row


def test_a_live_model_s_languages_are_asked_once():
    client = _Client(
        SimpleNamespace(
            capabilities=("word_timestamps", "stream"), stream_languages=("en",)
        )
    )
    assert StreamSupport.known("http://h", "m") is None
    assert StreamSupport.languages(client, "http://h", "m") == ("en",)
    assert StreamSupport.languages(client, "http://h", "m") == ("en",)
    assert client.asked == 1 and StreamSupport.known("http://h", "m") == ("en",)


def test_a_model_without_stream_streams_nothing():
    client = _Client(
        SimpleNamespace(capabilities=("prompt",), stream_languages=("en",))
    )
    assert StreamSupport.languages(client, "http://h", "whisper") == ()
    assert StreamSupport.known("http://h", "whisper") == ()


def test_a_failure_is_not_remembered():
    client = _Client(fail=OSError("down"))
    assert StreamSupport.languages(client, "http://h", "m") == ()
    assert StreamSupport.known("http://h", "m") is None
