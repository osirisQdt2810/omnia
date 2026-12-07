"""Chat with tools: the messages, the tools a model may call, and the turn it answers with.

A provider that can call tools (``LLMProvider.supports_tools``, ADR-070) is asked with a list of
:class:`ChatMessage` and the :class:`ToolSpec` it may use, and answers one :class:`ChatTurn`:
either text (its answer) or :class:`ToolCall` requests, or both. The agent loop
(``core/intelligence/assistant/agent``) runs the tools and sends their results back as ``tool`` messages.

These are the vendor-neutral shapes; each provider family translates them to its own wire
format (``openai_compatible/tool_wire.py``, ``gemini/tool_wire.py``).

Pure: stdlib only.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal, Optional

#: Who speaks a message.
Role = Literal["system", "user", "assistant", "tool"]


@dataclass(frozen=True)
class ToolSpec:
    """A tool the model may call.

    Attributes:
        name: Its name, as the model calls it (``search_notes``).
        description: What it does and when to use it, for the model.
        parameters: Its arguments as a JSON Schema object.
    """

    name: str
    description: str
    parameters: Mapping[str, Any] = field(
        default_factory=lambda: {"type": "object", "properties": {}}
    )


@dataclass(frozen=True)
class ToolCall:
    """One tool the model asked to run.

    Attributes:
        id: The call's id (the provider's, or one made up for a provider that gives none); its
            result is sent back under it.
        name: The tool's name, as the model wrote it (it may name no tool).
        arguments: Its arguments, read as a JSON object (``{}`` when they could not be read).
        raw_arguments: The arguments exactly as the model wrote them, sent back in the history.
        error: Why the arguments could not be read (``""`` when they could): the agent answers
            the call with it, so the model can try again.
        meta: Whatever the provider needs echoed back with the call (Gemini's thought
            signature), opaque to everyone else.
    """

    id: str
    name: str
    arguments: Mapping[str, Any] = field(default_factory=dict)
    raw_arguments: str = ""
    error: str = ""
    meta: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def parse(
        cls,
        call_id: str,
        name: str,
        raw: object,
        meta: Optional[Mapping[str, Any]] = None,
    ) -> ToolCall:
        """A call from its arguments as the wire carries them: JSON text, or an object already.

        Arguments that are not a JSON object (malformed JSON, a list, a string) give a call
        with :attr:`error` set rather than an exception: a small model writes such calls, and
        the answer to one is an observation saying what was wrong.
        """
        extra = dict(meta or {})
        if isinstance(raw, Mapping):
            return cls(call_id, name, dict(raw), json.dumps(raw), "", extra)
        text = "" if raw is None else str(raw)
        if not text.strip():
            return cls(call_id, name, {}, "{}", "", extra)
        try:
            value = json.loads(text)
        except ValueError as exc:
            return cls(
                call_id, name, {}, text, f"arguments are not valid JSON: {exc}", extra
            )
        if not isinstance(value, dict):
            return cls(
                call_id, name, {}, text, "arguments must be a JSON object", extra
            )
        return cls(call_id, name, value, text, "", extra)


@dataclass(frozen=True)
class ChatMessage:
    """One message of a chat with tools.

    Attributes:
        role: ``system``, ``user``, ``assistant`` or ``tool``.
        content: Its text (an assistant message asking for tools may have none).
        tool_calls: The tools an assistant message asked for.
        tool_call_id: The call a ``tool`` message answers.
        name: The tool a ``tool`` message answers for.
    """

    role: Role
    content: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    tool_call_id: str = ""
    name: str = ""

    @classmethod
    def system(cls, content: str) -> ChatMessage:
        """The rules."""
        return cls("system", content)

    @classmethod
    def user(cls, content: str) -> ChatMessage:
        """The learner's turn (the question and everything sent with it)."""
        return cls("user", content)

    @classmethod
    def assistant(
        cls, content: str = "", tool_calls: tuple[ToolCall, ...] = ()
    ) -> ChatMessage:
        """What the model said, and the tools it asked for."""
        return cls("assistant", content, tuple(tool_calls))

    @classmethod
    def tool(cls, call: ToolCall, content: str) -> ChatMessage:
        """A tool's result, answering ``call``."""
        return cls("tool", content, (), call.id, call.name)


@dataclass(frozen=True)
class ChatTurn:
    """What the model answered in one call.

    Attributes:
        text: What it wrote (its answer, when it asked for no tool).
        tool_calls: The tools it asked for, in order (several at once: run them all).
        usage: The call's token usage (``{"in", "out", "total"}``), when reported.
    """

    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    usage: Optional[dict[str, int]] = None

    @property
    def wants_tools(self) -> bool:
        """Whether the model asked for at least one tool."""
        return bool(self.tool_calls)
