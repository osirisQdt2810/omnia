"""``POST /v1/chat/completions``.

Validated and documented from this shape, but forwarded almost verbatim: the router declares
this dataclass for OpenAPI and basic validation, then sends ``await request.body()`` on to the
engine unchanged, so ``tools``, ``response_format`` and anything else Omnia never modelled still
reach llama.cpp (§2.8).

Holds ``ChatMessage``, ``ChatCompletionRequest``, ``ChatChoice``, ``ChatCompletion``,
``ChatCompletionChunk``.
"""

from __future__ import annotations

import dataclasses
from typing import Any, Optional


@dataclasses.dataclass(frozen=True)
class ChatMessage:
    role: str
    content: Any = ""


@dataclasses.dataclass(frozen=True)
class ChatCompletionRequest:
    model: str
    messages: tuple[ChatMessage, ...] = ()
    stream: bool = False
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None


@dataclasses.dataclass(frozen=True)
class ChatChoice:
    index: int
    message: ChatMessage
    finish_reason: Optional[str] = None


@dataclasses.dataclass(frozen=True)
class ChatCompletion:
    id: str
    model: str = ""
    choices: tuple[ChatChoice, ...] = ()
    created: int = 0
    object: str = "chat.completion"


@dataclasses.dataclass(frozen=True)
class ChatCompletionChunk:
    """One SSE ``data:`` line of a streamed reply; the stream itself is relayed as raw bytes
    (``StreamRelay``), so this shape documents it rather than decodes every line."""

    id: str
    model: str = ""
    choices: tuple[dict, ...] = ()
    created: int = 0
    object: str = "chat.completion.chunk"
