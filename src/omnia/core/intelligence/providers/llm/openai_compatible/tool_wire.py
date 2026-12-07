"""Chat with tools on the OpenAI wire: messages and tools out, a turn (or streamed calls) back.

The shapes every OpenAI-compatible server copies (OpenAI, OpenRouter, vLLM, llama.cpp with
``--jinja``, omnia-infer, ADR-070):

* a tool: ``{"type": "function", "function": {"name", "description", "parameters"}}``;
* the model's calls: ``message.tool_calls = [{"id", "type": "function", "function": {"name",
  "arguments": "<JSON text>"}}]``, with ``content`` null or text beside them;
* a call's result: ``{"role": "tool", "tool_call_id", "content"}``.

Streamed, the calls arrive in pieces: ``delta.tool_calls = [{"index", "id"?, "function":
{"name"?, "arguments"?: "<a piece of JSON>"}}]`` — :class:`StreamedToolCalls` joins them by
``index``.

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)


class OpenAIToolWire:
    """Writes a chat with tools as an OpenAI request, and reads the answer back."""

    @staticmethod
    def messages(messages: Sequence[ChatMessage]) -> list[dict[str, Any]]:
        """``messages`` as the request's ``messages``."""
        wire: list[dict[str, Any]] = []
        for message in messages:
            if message.role == "tool":
                wire.append(
                    {
                        "role": "tool",
                        "tool_call_id": message.tool_call_id,
                        "content": message.content,
                    }
                )
            elif message.role == "assistant" and message.tool_calls:
                wire.append(
                    {
                        # A string, never null: llama.cpp's template renderer and some
                        # gateways refuse a null content beside the calls.
                        "role": "assistant",
                        "content": message.content,
                        "tool_calls": [
                            {
                                "id": call.id,
                                "type": "function",
                                "function": {
                                    "name": call.name,
                                    "arguments": call.raw_arguments or "{}",
                                },
                            }
                            for call in message.tool_calls
                        ],
                    }
                )
            else:
                wire.append({"role": message.role, "content": message.content})
        return wire

    @staticmethod
    def tools(tools: Sequence[ToolSpec]) -> list[dict[str, Any]]:
        """``tools`` as the request's ``tools``."""
        return [
            {
                "type": "function",
                "function": {
                    "name": spec.name,
                    "description": spec.description,
                    "parameters": dict(spec.parameters),
                },
            }
            for spec in tools
        ]

    @classmethod
    def turn(cls, resp: Any, usage: Optional[dict[str, int]]) -> ChatTurn:
        """The turn a buffered ``/chat/completions`` answer holds.

        Raises:
            ProviderError: The answer is not a chat completion.
        """
        try:
            message = resp["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Unexpected chat response shape: {str(resp)[:500]}"
            ) from exc
        content = message.get("content") if isinstance(message, dict) else None
        raw_calls = message.get("tool_calls") if isinstance(message, dict) else None
        return ChatTurn(
            text=content if isinstance(content, str) else "",
            tool_calls=cls.calls(raw_calls),
            usage=usage,
        )

    @staticmethod
    def calls(raw_calls: Any) -> tuple[ToolCall, ...]:
        """The tool calls of a message's ``tool_calls`` (an entry with no name is skipped)."""
        if not isinstance(raw_calls, list):
            return ()
        calls = []
        for index, raw in enumerate(raw_calls):
            function = raw.get("function") if isinstance(raw, dict) else None
            if not isinstance(function, dict) or not function.get("name"):
                continue
            call_id = str(raw.get("id") or f"call_{index}")
            calls.append(
                ToolCall.parse(
                    call_id, str(function["name"]), function.get("arguments")
                )
            )
        return tuple(calls)


class StreamedToolCalls:
    """Joins the pieces of streamed tool calls (``delta.tool_calls``) by their ``index``."""

    def __init__(self) -> None:
        self._calls: dict[int, dict[str, str]] = {}

    def add(self, delta: Any) -> None:
        """Take one chunk's ``delta`` (anything without ``tool_calls`` is ignored)."""
        pieces = delta.get("tool_calls") if isinstance(delta, dict) else None
        if not isinstance(pieces, list):
            return
        for position, piece in enumerate(pieces):
            if not isinstance(piece, dict):
                continue
            try:
                index = int(piece.get("index", position))
            except (TypeError, ValueError):
                index = position
            slot = self._calls.setdefault(
                index, {"id": "", "name": "", "arguments": ""}
            )
            if piece.get("id"):
                slot["id"] = str(piece["id"])
            function = piece.get("function")
            if isinstance(function, dict):
                # The name arrives whole, in one piece: assign it once rather than append,
                # so a server that (non-compliantly) repeats it on every delta of this call
                # cannot turn it into "searchsearch".
                if function.get("name") and not slot["name"]:
                    slot["name"] = str(function["name"])
                if function.get("arguments"):
                    slot["arguments"] += str(function["arguments"])

    def calls(self) -> tuple[ToolCall, ...]:
        """Every call, in index order (one with no name is skipped)."""
        return tuple(
            ToolCall.parse(
                slot["id"] or f"call_{index}", slot["name"], slot["arguments"]
            )
            for index, slot in sorted(self._calls.items())
            if slot["name"]
        )
