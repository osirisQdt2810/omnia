"""Streaming (ADR-050): ``LLMProvider.stream_text`` and its server-sent-events override.

The base default must keep every provider working unchanged (one chunk, the buffered call's
own usage); the OpenAI-compatible override must read the SSE wire format every compatible
server speaks, including the parts that are easy to get wrong: the usage-only final chunk,
``[DONE]``, ``:`` keep-alives, a garbled line, and an error reported after the 200.
"""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.gemini.api import GeminiProvider
from omnia.core.intelligence.providers.llm.openai_compatible import (
    OpenAICompatibleProvider,
)
from omnia.core.intelligence.providers.llm.provider import PromptParts, StreamChunk
from tests.conftest import FakeHttpClient, FakeLLMProvider

_PARTS = PromptParts("Facts: x. ", "Question?")


def _sse(*events: object, done: bool = True) -> bytes:
    """An SSE body: one ``data:`` line per event, blank-line separated, then ``[DONE]``."""
    lines: list[str] = []
    for event in events:
        data = event if isinstance(event, str) else json.dumps(event)
        lines += [f"data: {data}", ""]
    if done:
        lines += ["data: [DONE]", ""]
    return "\n".join(lines).encode()


def _delta(text: str) -> dict:
    return {
        "object": "chat.completion.chunk",
        "choices": [{"delta": {"content": text}}],
    }


_USAGE = {
    "choices": [],
    "usage": {"prompt_tokens": 9, "completion_tokens": 3, "total_tokens": 12},
}


def _openai(http: FakeHttpClient, **kwargs) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(api_key="k", model="m", http=http, **kwargs)


class TestStreamChunk:
    def test_defaults_to_an_empty_piece_without_usage(self):
        assert StreamChunk() == StreamChunk(text="", usage=None)


class TestTheDefaultYieldsOneChunk:
    def test_a_provider_without_an_override_streams_its_whole_answer_once(self):
        chunks = list(FakeLLMProvider(text="whole answer").stream_text(_PARTS))
        assert [c.text for c in chunks] == ["whole answer"]

    def test_the_one_chunk_carries_the_buffered_calls_usage(self):
        http = FakeHttpClient(
            json={
                "candidates": [{"content": {"parts": [{"text": "ok"}]}}],
                "usageMetadata": {"promptTokenCount": 4, "candidatesTokenCount": 1},
            }
        )
        provider = GeminiProvider(api_key="k", model="g", http=http)
        [chunk] = list(provider.stream_text(_PARTS, system="rules"))
        assert chunk.text == "ok"
        assert chunk.usage is not None and chunk.usage["in"] == 4

    def test_it_sends_the_joined_prompt_like_a_cached_text_call(self):
        seen: dict = {}

        class _Capturing(FakeLLMProvider):
            def generate_cached_text(self, parts, **kwargs):
                seen["parts"] = parts
                seen.update(kwargs)
                return "out", None

        list(
            _Capturing().stream_text(_PARTS, system="s", temperature=0.2, max_tokens=5)
        )
        assert seen == {
            "parts": _PARTS,
            "system": "s",
            "temperature": 0.2,
            "max_tokens": 5,
        }


class TestOpenAIStreamRequest:
    def test_it_posts_the_chat_payload_with_stream_on_and_usage_requested(self):
        http = FakeHttpClient(data=_sse(_delta("hi")))
        list(
            _openai(http).stream_text(
                _PARTS, system="rules", max_tokens=300, temperature=0.2
            )
        )
        [(method, url, payload, headers)] = http.calls
        assert method == "post_json_lines"
        assert url.endswith("/chat/completions")
        assert payload["stream"] is True
        assert payload["stream_options"] == {"include_usage": True}
        assert payload["messages"] == [
            {"role": "system", "content": "rules"},
            {"role": "user", "content": _PARTS.joined()},
        ]
        assert payload["max_tokens"] == 300 and payload["temperature"] == 0.2
        assert headers["Accept"] == "text/event-stream"
        assert headers["Authorization"] == "Bearer k"

    def test_the_cache_marker_is_kept_when_the_endpoint_accepts_it(self):
        http = FakeHttpClient(data=_sse(_delta("hi")))
        list(_openai(http, prompt_cache_control=True).stream_text(_PARTS))
        content = http.calls[0][2]["messages"][-1]["content"]
        assert content[0]["cache_control"] == {"type": "ephemeral"}

    def test_nothing_is_sent_until_the_first_chunk_is_asked_for(self):
        http = FakeHttpClient(data=_sse(_delta("hi")))
        stream = _openai(http).stream_text(_PARTS)
        assert http.calls == []
        next(stream)
        assert len(http.calls) == 1


class TestOpenAIStreamParsing:
    def test_pieces_arrive_in_order_and_concatenate_to_the_answer(self):
        http = FakeHttpClient(
            data=_sse(_delta("Auto "), _delta("Flip"), _delta(" waits."))
        )
        chunks = list(_openai(http).stream_text(_PARTS))
        assert "".join(c.text for c in chunks) == "Auto Flip waits."
        assert all(c.usage is None for c in chunks)

    def test_the_usage_chunk_is_yielded_once_after_the_text(self):
        http = FakeHttpClient(data=_sse(_delta("a"), _delta("b"), _USAGE))
        chunks = list(_openai(http).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["a", "b", ""]
        assert chunks[-1].usage == {"in": 9, "out": 3, "total": 12}
        assert sum(c.usage is not None for c in chunks) == 1

    def test_usage_on_the_last_text_chunk_is_reported_after_it(self):
        last = {**_delta("b"), "usage": _USAGE["usage"]}
        chunks = list(
            _openai(FakeHttpClient(data=_sse(_delta("a"), last))).stream_text(_PARTS)
        )
        assert [c.text for c in chunks] == ["a", "b", ""]
        assert chunks[-1].usage == {"in": 9, "out": 3, "total": 12}

    def test_done_ends_the_stream_even_if_bytes_follow(self):
        body = _sse(_delta("kept")) + _sse(_delta("after done"), done=False)
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["kept"]

    def test_a_stream_without_done_ends_at_the_end_of_input(self):
        body = _sse(_delta("a"), _delta("b"), done=False)
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["a", "b"]

    def test_keep_alives_other_fields_and_malformed_lines_are_skipped(self):
        body = b"\n".join(
            [
                b": OPENROUTER PROCESSING",
                b"",
                b"event: message",
                b"id: 7",
                b"data: {not json",
                b"data: [1, 2]",
                _sse(_delta("ok")).rstrip(b"\n"),
            ]
        )
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["ok"]

    def test_role_only_and_empty_deltas_yield_nothing(self):
        role = {"choices": [{"delta": {"role": "assistant"}}]}
        empty = {"choices": [{"delta": {"content": ""}}]}
        null = {"choices": [{"delta": {"content": None}}]}
        body = _sse(role, empty, null, _delta("x"))
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["x"]

    def test_crlf_line_endings_and_no_space_after_data_are_read(self):
        body = b'data:{"choices":[{"delta":{"content":"hi"}}]}\r\n\r\ndata:[DONE]\r\n'
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["hi"]

    def test_an_error_reported_inside_the_stream_raises(self):
        body = _sse(_delta("part"), {"error": {"message": "overloaded", "code": 502}})
        stream = _openai(FakeHttpClient(data=body)).stream_text(_PARTS)
        assert next(stream).text == "part"
        with pytest.raises(ProviderError, match="overloaded"):
            next(stream)

    def test_an_empty_error_key_on_every_chunk_is_not_an_error(self):
        # Some gateways send ``"error": null`` on every chunk; only a real error aborts.
        body = _sse({**_delta("he"), "error": None}, {**_delta("llo"), "error": {}})
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["he", "llo"]

    def test_the_streamed_usage_is_left_for_external_readers(self):
        provider = _openai(FakeHttpClient(data=_sse(_delta("a"), _USAGE)))
        list(provider.stream_text(_PARTS))
        assert provider.last_usage == {"in": 9, "out": 3, "total": 12}

    def test_an_early_stop_leaves_no_earlier_calls_usage_behind(self):
        provider = _openai(FakeHttpClient(data=_sse(_delta("a"), _delta("b"), _USAGE)))
        provider.last_usage = {"in": 999, "out": 999, "total": 1998}
        stream = provider.stream_text(_PARTS)
        next(stream)
        stream.close()  # type: ignore[attr-defined]
        assert provider.last_usage is None


def _thinking(text: str, finish: object = None) -> dict:
    return {
        "choices": [{"delta": {"reasoning_content": text}, "finish_reason": finish}]
    }


class TestAReasoningModelsThinking:
    """vLLM streams a reasoning model's thinking as ``delta.reasoning_content``."""

    def test_thinking_is_never_part_of_the_answer(self):
        body = _sse(_thinking("Let me see."), _delta("Auto Flip waits."))
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert "".join(c.text for c in chunks) == "Auto Flip waits."

    def test_a_budget_spent_thinking_raises_rather_than_answering_nothing(self):
        # gemma-4-26b on vLLM, 500 tokens: 500 deltas of thinking, finish_reason "length".
        body = _sse(_thinking("The user wants"), _thinking(" to know", "length"))
        with pytest.raises(ProviderError, match="thinking"):
            list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))

    def test_an_answer_cut_at_the_budget_after_thinking_is_kept(self):
        last = {"choices": [{"delta": {"content": "b"}, "finish_reason": "length"}]}
        body = _sse(_thinking("hmm"), _delta("a"), last)
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert "".join(c.text for c in chunks) == "ab"

    def test_thinking_that_ends_with_nothing_said_is_not_a_budget_error(self):
        body = _sse(_thinking("nothing to add", "stop"))
        assert list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS)) == []


class TestABodyThatIsNotAStream:
    """An endpoint that ignores ``stream: true``, or reports an error as plain JSON with a 200."""

    def test_a_buffered_completion_is_yielded_as_one_piece_with_its_usage(self):
        body = json.dumps(
            {
                "choices": [{"message": {"content": "the answer"}}],
                "usage": _USAGE["usage"],
            },
            indent=2,  # several lines, none of them ``data:``
        ).encode()
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["the answer", ""]
        assert chunks[-1].usage == {"in": 9, "out": 3, "total": 12}

    def test_a_plain_json_error_is_raised(self):
        body = b'{"error": {"message": "no such model", "code": 404}}'
        with pytest.raises(ProviderError, match="no such model"):
            list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))

    def test_an_unknown_json_shape_is_raised(self):
        with pytest.raises(ProviderError, match="Unexpected chat response shape"):
            list(_openai(FakeHttpClient(data=b'{"id": "x"}')).stream_text(_PARTS))

    def test_a_body_that_is_neither_raises_with_what_arrived(self):
        body = b"<html>upstream down</html>"
        with pytest.raises(ProviderError, match=r"Not a chat stream.*upstream down"):
            list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))

    def test_an_empty_body_with_nothing_buffered_either_raises(self):
        # An empty stream is asked again buffered (TestAnEmptyStream); an answer that is not
        # a chat reply there either is an error, never a silent empty answer.
        with pytest.raises(ProviderError):
            list(_openai(FakeHttpClient(data=b"", json={})).stream_text(_PARTS))

    def test_keep_alives_before_real_data_are_still_a_stream(self):
        body = b": PROCESSING\n\n" + _sse(_delta("ok"))
        chunks = list(_openai(FakeHttpClient(data=body)).stream_text(_PARTS))
        assert [c.text for c in chunks] == ["ok"]


class _ClosableLines:
    """A line iterator that records whether it was closed (the connection, in real life)."""

    def __init__(self, body: bytes) -> None:
        self._lines = iter(body.splitlines())
        self.closed = False

    def __iter__(self):
        return self

    def __next__(self) -> bytes:
        return next(self._lines)

    def close(self) -> None:
        self.closed = True


class _LinesHttp(FakeHttpClient):
    def __init__(self, lines: _ClosableLines) -> None:
        super().__init__()
        self.lines = lines

    def post_json_lines(self, url, payload, *, headers=None, timeout=None):
        self.calls.append(("post_json_lines", url, payload, headers))
        return self.lines


class TestOpenAIStreamCancellation:
    def test_closing_the_stream_early_closes_the_connection(self):
        http = _LinesHttp(_ClosableLines(_sse(_delta("a"), _delta("b"), _USAGE)))
        stream = _openai(http).stream_text(_PARTS)
        assert next(stream).text == "a"
        stream.close()  # type: ignore[attr-defined]
        assert http.lines.closed is True

    def test_a_finished_stream_closes_the_connection_too(self):
        http = _LinesHttp(_ClosableLines(_sse(_delta("a"))))
        list(_openai(http).stream_text(_PARTS))
        assert http.lines.closed is True


class _StrictHttp(FakeHttpClient):
    """A server that answers 400 to a request carrying ``stream_options``."""

    def __init__(self, body: bytes, status: int = 400) -> None:
        super().__init__()
        self.body = body
        self.status = status

    def post_json_lines(self, url, payload, *, headers=None, timeout=None):
        self.calls.append(("post_json_lines", url, dict(payload), headers))
        if "stream_options" in payload:

            def refused():
                raise ProviderError("HTTP 400: unknown field", status_code=self.status)
                yield b""  # pragma: no cover (makes this a generator, as the real one is)

            return refused()
        return iter(self.body.splitlines())


class TestAStrictServer:
    def test_a_400_for_stream_options_is_asked_once_more_without_it(self):
        http = _StrictHttp(_sse(_delta("a"), _delta("b")))

        chunks = list(_openai(http).stream_text(_PARTS))

        assert "".join(c.text for c in chunks) == "ab"
        assert [("stream_options" in call[2]) for call in http.calls] == [True, False]
        assert all(call[2]["stream"] is True for call in http.calls)

    def test_any_other_failure_is_not_retried(self):
        http = _StrictHttp(_sse(_delta("a")), status=401)

        with pytest.raises(ProviderError):
            list(_openai(http).stream_text(_PARTS))

        assert len(http.calls) == 1


class _EmptyStreamHttp(FakeHttpClient):
    """A gateway that answers a streamed request with an empty 200, and a buffered one fine."""

    def post_json_lines(self, url, payload, *, headers=None, timeout=None):
        self.calls.append(("post_json_lines", url, dict(payload), headers))
        return iter([])


class TestAnEmptyStream:
    def test_an_empty_200_is_answered_by_one_buffered_call(self):
        http = _EmptyStreamHttp(
            json={
                "choices": [{"message": {"content": "the answer"}}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 2},
            }
        )

        chunks = list(_openai(http).stream_text(_PARTS))

        assert [c.text for c in chunks if c.text] == ["the answer"]
        assert [c.usage for c in chunks if c.usage] == [{"in": 5, "out": 2, "total": 0}]
        assert [call[0] for call in http.calls] == ["post_json_lines", "post_json"]
