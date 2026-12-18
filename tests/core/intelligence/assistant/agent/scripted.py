"""A scripted chat model and simple tools, for the agent's tests (no network, no Anki)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from omnia.core.intelligence.assistant.agent import Tool, ToolResult
from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)
from omnia.core.intelligence.providers.llm.provider import StreamChunk


def call(name: str, arguments: Any = None, call_id: str = "") -> ToolCall:
    """A tool call as a provider reads it (arguments as JSON text or an object)."""
    return ToolCall.parse(call_id or f"call_{name}", name, arguments or {})


class ScriptedModel:
    """Answers each model call with the next turn of its script; records what it was asked."""

    def __init__(self, *turns: ChatTurn, pieces: int = 1) -> None:
        self.turns = list(turns)
        self.asked: list[dict[str, Any]] = []
        self.closed = 0
        self._pieces = pieces

    def stream_chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Any = None,
        max_tokens: Any = None,
    ):
        self.asked.append(
            {
                "messages": list(messages),
                "tools": [t.name for t in tools],
                "max_tokens": max_tokens,
            }
        )
        turn = self.turns.pop(0) if self.turns else ChatTurn("(no more script)")
        if isinstance(turn, Exception):
            raise turn
        try:
            if turn.text:
                size = max(1, len(turn.text) // self._pieces)
                for start in range(0, len(turn.text), size):
                    yield StreamChunk(text=turn.text[start : start + size])
            yield turn
        finally:
            self.closed += 1


class EchoTool(Tool):
    """Answers with what it was asked for; counts its runs."""

    name = "echo"
    description = "Say a word back."
    parameters: Mapping[str, Any] = {
        "type": "object",
        "properties": {"word": {"type": "string"}, "times": {"type": "integer"}},
        "required": ["word"],
    }

    def __init__(self, content: str = "", tail: str = "") -> None:
        self.runs: list[Mapping[str, Any]] = []
        self._content = content
        self._tail = tail

    def label(self, arguments: Mapping[str, Any]) -> str:
        return f"Echoing {arguments.get('word')}…"

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        self.runs.append(dict(arguments))
        text = self._content or f"echo: {arguments['word']}"
        return ToolResult(text, sources=(f"src:{arguments['word']}",), tail=self._tail)


class FailingTool(Tool):
    """Raises whenever it runs."""

    name = "broken"
    description = "Always fails."

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        raise RuntimeError("disk on fire")


class WritingTool(Tool):
    """A tool that would change something."""

    name = "delete_note"
    description = "Deletes a note."
    read_only = False

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        return ToolResult("deleted")
