"""``RecordingLLMProvider.stream_text``: one usage row per streamed call, whatever happens.

A streamed answer reports its usage once, at the end, and a reader may stop it before that
end. The recorder must write exactly one row in both cases, none when the stream fails, and
must enter the wrapped provider's own streaming override rather than a buffered default.
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.hub.usage import RecordingLLMProvider
from omnia.core.intelligence.providers.llm.contract import PromptParts, StreamChunk
from tests.conftest import FakeLLMProvider

_PARTS = PromptParts("head ", "tail")


class _Recorder:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def record(self, **kwargs) -> None:
        self.calls.append(kwargs)


class _StreamingLLM(FakeLLMProvider):
    """Streams fixed pieces, then a usage-only chunk; remembers whether it was closed."""

    def __init__(self, pieces=("Auto ", "Flip"), usage=None, fail_after=None) -> None:
        super().__init__()
        self._pieces = pieces
        self._usage = usage if usage is not None else {"in": 7, "out": 2, "total": 9}
        self._fail_after = fail_after
        self.closed = False
        self.seen: dict = {}

    def stream_text(self, parts, *, system=None, temperature=None, max_tokens=None):
        self.seen = {
            "system": system,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            for index, piece in enumerate(self._pieces):
                if index == self._fail_after:
                    raise ProviderError("connection reset")
                yield StreamChunk(text=piece)
            yield StreamChunk(usage=self._usage)
        finally:
            self.closed = True


class TestRecordingStream:
    def test_the_chunks_pass_through_unchanged(self):
        wrapper = RecordingLLMProvider(_StreamingLLM(), _Recorder(), model="m")
        chunks = list(wrapper.stream_text(_PARTS))
        assert [c.text for c in chunks] == ["Auto ", "Flip", ""]
        assert chunks[-1].usage == {"in": 7, "out": 2, "total": 9}

    def test_a_finished_stream_records_one_row_with_its_tokens(self):
        rec = _Recorder()
        list(
            RecordingLLMProvider(_StreamingLLM(), rec, model="m").stream_text(
                _PARTS, system="sys"
            )
        )
        [call] = rec.calls
        assert call["kind"] == "text" and call["model"] == "m"
        assert call["in_chars"] == len("head tail") + len("sys")
        assert call["out_chars"] == len("Auto Flip")
        assert call["in_tokens"] == 7 and call["out_tokens"] == 2

    def test_stopping_early_records_one_row_for_the_text_that_arrived(self):
        rec = _Recorder()
        inner = _StreamingLLM()
        stream = RecordingLLMProvider(inner, rec, model="m").stream_text(_PARTS)
        assert next(stream).text == "Auto "
        assert rec.calls == []  # nothing until the stream ends
        stream.close()  # type: ignore[attr-defined]
        [call] = rec.calls
        assert call["out_chars"] == len("Auto ")
        assert call["in_tokens"] == 0  # the usage chunk never arrived
        assert inner.closed is True

    def test_a_stream_failing_before_any_text_records_nothing_and_raises(self):
        rec = _Recorder()
        stream = RecordingLLMProvider(
            _StreamingLLM(fail_after=0), rec, model="m"
        ).stream_text(_PARTS)
        with pytest.raises(ProviderError):
            list(stream)
        assert rec.calls == []

    def test_a_stream_failing_after_text_records_the_text_that_was_paid_for(self):
        rec = _Recorder()
        stream = RecordingLLMProvider(
            _StreamingLLM(fail_after=1), rec, model="m"
        ).stream_text(_PARTS)
        with pytest.raises(ProviderError):
            list(stream)
        [call] = rec.calls
        assert call["out_chars"] == len("Auto ")
        assert call["in_tokens"] == 0  # the usage chunk never arrived

    def test_a_stream_never_started_records_nothing(self):
        rec = _Recorder()
        RecordingLLMProvider(_StreamingLLM(), rec, model="m").stream_text(_PARTS)
        assert rec.calls == []

    def test_the_recorded_default_temperature_and_explicit_values_are_forwarded(self):
        inner = _StreamingLLM()
        wrapper = RecordingLLMProvider(inner, _Recorder(), model="m")
        list(wrapper.stream_text(_PARTS))
        assert inner.seen["temperature"] == 0.7
        list(wrapper.stream_text(_PARTS, system="s", temperature=0.2, max_tokens=300))
        assert inner.seen == {"system": "s", "temperature": 0.2, "max_tokens": 300}

    def test_a_failing_recorder_never_breaks_the_stream(self):
        class _Raising:
            def record(self, **kwargs) -> None:
                raise RuntimeError("disk full")

        wrapper = RecordingLLMProvider(_StreamingLLM(), _Raising(), model="m")
        assert "".join(c.text for c in wrapper.stream_text(_PARTS)) == "Auto Flip"

    def test_the_last_usage_is_proxied_for_external_readers(self):
        wrapper = RecordingLLMProvider(_StreamingLLM(), _Recorder(), model="m")
        list(wrapper.stream_text(_PARTS))
        assert wrapper.last_usage == {"in": 7, "out": 2, "total": 9}
