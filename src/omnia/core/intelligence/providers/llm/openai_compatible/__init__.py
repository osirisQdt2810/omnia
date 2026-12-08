"""OpenAI-compatible LLM provider (OpenAI, OpenRouter, or any compatible endpoint).

The provider talks to any ``/chat/completions`` + ``/images/generations`` compatible API: text,
streamed text (ADR-050), JSON mode, images, and chat with tools (ADR-070).

Modules:

- ``api``: :class:`OpenAICompatibleProvider`, the provider itself (registered as
  ``openai``, ``openrouter`` and ``openai_compatible``).
- ``listed_model``: :class:`ListedModel`, one model ``GET /models`` lists, and its kind.
- ``served_window``: :class:`ServedWindow`, the context window the server serves a model with.
- ``stream_decoder``: :class:`ChatStreamDecoder`, a streamed answer's text, tool calls and usage.
- ``tool_wire``: :class:`OpenAIToolWire`, a chat with tools on the OpenAI wire, both ways.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.llm.openai_compatible.api import (
    OpenAICompatibleProvider,
)
from omnia.core.intelligence.providers.llm.openai_compatible.listed_model import (
    MODEL_KINDS,
    ListedModel,
)
from omnia.core.intelligence.providers.llm.openai_compatible.served_window import (
    ServedWindow,
)
from omnia.core.intelligence.providers.llm.openai_compatible.stream_decoder import (
    ChatStreamDecoder,
)
from omnia.core.intelligence.providers.llm.openai_compatible.tool_wire import (
    OpenAIToolWire,
    StreamedToolCalls,
)

__all__ = [
    "MODEL_KINDS",
    "ChatStreamDecoder",
    "ListedModel",
    "OpenAICompatibleProvider",
    "OpenAIToolWire",
    "ServedWindow",
    "StreamedToolCalls",
]
