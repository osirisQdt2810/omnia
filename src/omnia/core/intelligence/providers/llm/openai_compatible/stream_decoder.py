"""Reads a streamed ``/chat/completions`` answer (server-sent events): text, tool calls, usage."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from typing import Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import ToolCall
from omnia.core.intelligence.providers.llm.openai_compatible.tool_wire import (
    OpenAIToolWire,
    StreamedToolCalls,
)


class ChatStreamDecoder:
    """Reads a streamed ``/chat/completions`` answer (server-sent events) into text pieces.

    The wire format is the one OpenAI defined and every compatible server copies: ``data:
    {json}`` lines, each a ``chat.completion.chunk`` whose ``choices[0].delta.content`` is the
    next piece of text, separated by blank lines, ended by ``data: [DONE]``. With
    ``stream_options.include_usage`` the last JSON chunk has empty ``choices`` and the call's
    ``usage``. Lines starting with ``:`` are keep-alive comments (OpenRouter sends them while a
    model is queued). An ``error`` object in a chunk is a failure the server could only report
    after the 200 had gone out, so it is raised, not shown. A request with tools streams its
    tool calls in pieces too (``delta.tool_calls``): they are joined, and read with
    :meth:`tool_calls` once the stream ends (ADR-070).

    A line that is not JSON is skipped rather than fatal: one garbled keep-alive must not throw
    away an answer the learner is watching arrive.

    A reasoning model streams its thinking apart from the answer (``delta.reasoning_content``
    on vLLM, ``delta.reasoning`` on OpenRouter): it is never yielded. When the whole budget went
    on it — the stream ends with ``finish_reason: "length"``, thinking and no text or tool
    call — that is raised, as the Gemini provider does: an empty answer would reach the
    learner as "the guides don't say" with nothing in the log (gemma-4-26b on vLLM, asked
    for 500 tokens, thought for all of them).

    A body with no ``data:`` line at all is not a stream. Some endpoints ignore ``stream: true``
    and answer with the ordinary buffered completion, and some gateways report a bad model or
    key as a plain JSON error with a 200. Skipping those lines would turn both into a silent
    empty answer, so the body is read as a buffered reply instead: its text is yielded as one
    piece, its error is raised, and anything else is raised as an unexpected shape.
    """

    _DONE = "[DONE]"
    #: Where a reasoning model's thinking streams (vLLM, OpenRouter).
    _REASONING = ("reasoning_content", "reasoning")
    # How much of a non-SSE body is kept to read as a buffered reply; a chat answer is far
    # smaller, and a runaway body must not grow memory without bound.
    _BUFFER_LIMIT = 1 << 20

    def __init__(self) -> None:
        self.usage: Optional[dict[str, int]] = None
        self._calls = StreamedToolCalls()
        self._buffered_calls: tuple[ToolCall, ...] = ()
        self._finish = ""
        self._thought = False
        self._wrote = False

    @staticmethod
    def usage_of(resp: object) -> Optional[dict[str, int]]:
        """Token usage of an OpenAI-compatible chat response or chunk (None if absent).

        ``prompt_tokens_details.cached_tokens`` — the part of ``prompt_tokens`` the endpoint
        served from its prompt cache — is reported under ``"cached"``, and only when non-zero
        (matching Gemini's shape, and keeping the dict unchanged for an endpoint that reports
        no cache at all). It is what makes prompt caching measurable rather than assumed.
        """
        usage = resp.get("usage") if isinstance(resp, dict) else None
        if not isinstance(usage, dict):
            return None
        counts = {
            "in": int(usage.get("prompt_tokens", 0)),
            "out": int(usage.get("completion_tokens", 0)),
            "total": int(usage.get("total_tokens", 0)),
        }
        details = usage.get("prompt_tokens_details")
        cached = (
            int(details.get("cached_tokens", 0) or 0)
            if isinstance(details, dict)
            else 0
        )
        if cached:
            counts["cached"] = cached
        return counts

    def texts(self, lines: Iterable[bytes]) -> Iterator[str]:
        """Yield each non-empty text piece, in order; stop at ``[DONE]`` or the end of input.

        Raises:
            ProviderError: When the server reports an error inside the stream, or the body is
                neither a stream nor a buffered chat reply.
        """
        saw_data = False
        other: list[bytes] = []
        kept = 0
        for raw in lines:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                # Blank separators, ``:`` keep-alives, ``event:``/``id:`` fields — or, while no
                # ``data:`` line has come, possibly a buffered reply (see the class docstring).
                if not saw_data and kept < self._BUFFER_LIMIT:
                    other.append(raw)
                    kept += len(raw)
                continue
            saw_data = True
            data = line[len("data:") :].strip()
            if data == self._DONE:
                break
            try:
                chunk = json.loads(data)
            except ValueError:
                continue
            if not isinstance(chunk, dict):
                continue
            # Truthiness, not presence: some gateways put ``"error": null`` on every chunk.
            error = chunk.get("error")
            if error:
                raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                    f"Stream error: {str(error)[:500]}"
                )
            self.usage = self.usage_of(chunk) or self.usage
            self._finish = self._finish_of(chunk) or self._finish
            delta = self._delta(chunk)
            self._calls.add(delta)
            content = delta.get("content") if isinstance(delta, dict) else None
            if isinstance(content, str) and content:
                self._wrote = True
                yield content
            elif isinstance(delta, dict) and any(
                delta.get(key) for key in self._REASONING
            ):
                self._thought = True
        if not saw_data:
            yield from self._buffered(b"\n".join(other))
        elif self._only_thought():
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                "The model spent its whole answer budget thinking and wrote no answer "
                "(finish_reason=length)"
            )

    def _only_thought(self) -> bool:
        """Whether the stream was cut at its budget with nothing but thinking in it."""
        return (
            self._finish == "length"
            and self._thought
            and not self._wrote
            and not self._calls.calls()
        )

    def tool_calls(self) -> tuple[ToolCall, ...]:
        """The tool calls the answer asked for (read once the stream has ended)."""
        return self._buffered_calls or self._calls.calls()

    def _buffered(self, body: bytes) -> Iterator[str]:
        """Read a body that carried no ``data:`` line as an ordinary chat reply."""
        try:
            resp = json.loads(body) if body.strip() else None
        except ValueError:
            resp = None
        if not isinstance(resp, dict):
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Not a chat stream: {body[:500].decode('utf-8', 'replace')!r}"
            )
        error = resp.get("error")
        if error:
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Stream error: {str(error)[:500]}"
            )
        turn = OpenAIToolWire.turn(resp, self.usage_of(resp))
        self.usage = turn.usage
        self._buffered_calls = turn.tool_calls
        if turn.text:
            yield turn.text

    @staticmethod
    def _finish_of(chunk: dict[str, Any]) -> str:
        choices = chunk.get("choices")
        if not isinstance(choices, list) or not choices:
            return ""
        first = choices[0]
        reason = first.get("finish_reason") if isinstance(first, dict) else None
        return reason if isinstance(reason, str) else ""

    @staticmethod
    def _delta(chunk: dict[str, Any]) -> Any:
        choices = chunk.get("choices")
        if not isinstance(choices, list) or not choices:
            return None
        first = choices[0]
        return first.get("delta") if isinstance(first, dict) else None
