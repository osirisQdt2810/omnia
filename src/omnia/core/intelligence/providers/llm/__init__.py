"""LLM provider package — interface, registry, and the curated provider/model catalog data.

The provider/model literals the settings catalog offers live HERE (with the providers), not in
``core/intelligence/providers/hub/views/catalog`` — that module is a thin functions-only aggregator over this
data. Pure module — no Anki imports; never imports ``omnia.core.intelligence.providers.hub.views.catalog``.

Modules:

- ``provider``: LLM provider interface.
- ``chat``: Chat with tools: the messages, the tools a model may call, the turn it answers with
  (ADR-070).
- ``context_window``: :class:`ContextWindow`, how many tokens one request to a model may hold.
- ``gemini``: Google Gemini, a package: the AI Studio provider (``api``), the Vertex AI one
  (``vertex``) and their tool wire.
- ``judging``: A learner's words judged by a text model: :class:`Fence` around them in the
  request, :class:`JsonReply` read with nothing taken on trust.
- ``openai_compatible``: OpenAI-compatible LLM provider (OpenAI, OpenRouter, or any compatible
  endpoint), a package: the provider, its stream decoder and its tool wire.
- ``registry``: The LLM binding of the generic provider registry.
- ``window_cache``: :class:`WindowCache`, each model's window, read once per process.
"""

from __future__ import annotations

# Import every provider module so its ``@register_llm`` runs at package import (mirrors how
# ``plugins/__init__.py`` imports each feature). The registry is empty until these run.
# isort: off
from omnia.core.intelligence.providers.llm.gemini import api as gemini
from omnia.core.intelligence.providers.llm.gemini import vertex as gemini_vertex
from omnia.core.intelligence.providers.llm import openai_compatible

# isort: on
from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.intelligence.providers.llm.judging import (
    Fence,
    JsonReply,
    ReplyError,
)
from omnia.core.intelligence.providers.llm.provider import (
    ChatStreamItem,
    LLMProvider,
    StreamChunk,
)
from omnia.core.intelligence.providers.llm.registry import (
    available_keyless_llm_providers,
    available_llm_providers,
    available_llm_providers_requiring_api,
    create_llm_provider,
)

# LLM providers offered for text/image generation in Smart Notes. Still a deliberate subset of
# the registered ones — the bare ``openai`` name stays out, because OpenRouter already proxies
# the hosted OpenAI family and two routes to one vendor is a choice with no content.
#
# A server of your own is offered too, just not from this list: each one is a NAMED endpoint
# the user adds under Keys, which ``catalog.providers_with_custom`` appends to both pickers. The
# single ``openai_compatible`` slot that used to stand for "your own server" was retired
# (ADR-022). Its id stays registered — every named endpoint is built through it — and a field
# that pinned it still resolves, but it is no longer something to pick.
LLM_PROVIDERS: list[str] = [
    "gemini",
    "gemini_vertex",
    "openrouter",
]

# Text models per LLM provider (curated defaults; the GUI merges in the user's saved model).
#
# The two Gemini endpoints get SEPARATE lists on purpose: they retire ids on different
# schedules, so one shared constant meant delisting an id for AI Studio silently removed it
# from Vertex too. Verified live 2026-08-14: AI Studio answers 404 "no longer available to new
# users" for gemini-2.5-* (and 2.0/1.5), while Vertex still serves 2.5-flash and 2.5-pro — which
# is also the shipped Vertex default and what the Vertex integration test pins.
#
# An id earns its place by ANSWERING, not by being listed: ListModels keeps returning retired
# ids, so confirm a candidate with a real call before adding it —
#   curl -sX POST ".../v1beta/models/<id>:generateContent?key=$KEY" \
#        -H 'Content-Type: application/json' -d '{"contents":[{"parts":[{"text":"hi"}]}]}'
_GEMINI_AI_STUDIO_TEXT_MODELS: list[str] = [
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-pro",
    "gemini-3.0-flash",
    "gemini-3.0-pro",
]
_GEMINI_VERTEX_TEXT_MODELS: list[str] = [
    *_GEMINI_AI_STUDIO_TEXT_MODELS,
    # Still served by Vertex after AI Studio retired them (checked live).
    "gemini-2.5-flash",
    "gemini-2.5-pro",
]
_OPENROUTER_TEXT_MODELS: list[str] = [
    "openai/gpt-4o-mini",
    "openai/gpt-4o",
    "anthropic/claude-3.5-sonnet",
    "google/gemini-2.0-flash-001",
    "meta-llama/llama-3.1-70b-instruct",
    "deepseek/deepseek-chat",
]
# A named endpoint has no entry, deliberately: the ids on a server of your own are whatever its
# operator named them — "omnia-local", "llama3", a HuggingFace path — so any curated list would
# be wrong for everyone. The catalog merges the endpoint's configured model in, which is the
# whole list that can honestly be offered.
_TEXT_MODELS: dict[str, list[str]] = {
    "gemini": list(_GEMINI_AI_STUDIO_TEXT_MODELS),
    "gemini_vertex": list(_GEMINI_VERTEX_TEXT_MODELS),
    "openrouter": list(_OPENROUTER_TEXT_MODELS),
}

# Image models per LLM provider — ONLY ids that actually return an inline image through the
# implemented ``:generateContent`` + ``responseModalities`` path (verified live against Vertex).
# Deliberately excluded: "gemini-3.0-flash-image" (404 — not a served model id) and
# "imagen-3.0-generate-002" (Imagen is a ``:predict``-only model, not a generateContent model, so
# it 404s on this path; add it back only alongside a dedicated :predict implementation).
_GEMINI_IMAGE_MODELS: list[str] = [
    "gemini-3.1-flash-image",
    "gemini-2.5-flash-image",
]
# Only providers that actually generate images via the implemented path. OpenRouter is
# deliberately absent: it has no OpenAI-style /images/generations endpoint (image output is
# only via /chat/completions modalities), so offering it here would just 404. A named endpoint
# is absent too and still offered for images: ``catalog.providers_with_custom`` appends every
# one to the image picker, since a server of your own may serve /images/generations.
_IMAGE_MODELS: dict[str, list[str]] = {
    "gemini": list(_GEMINI_IMAGE_MODELS),
    "gemini_vertex": list(_GEMINI_IMAGE_MODELS),
}

__all__ = [
    "LLM_PROVIDERS",
    "ChatMessage",
    "ChatStreamItem",
    "ChatTurn",
    "ContextWindow",
    "Fence",
    "JsonReply",
    "LLMProvider",
    "ReplyError",
    "StreamChunk",
    "ToolCall",
    "ToolSpec",
    "available_keyless_llm_providers",
    "available_llm_providers",
    "available_llm_providers_requiring_api",
    "create_llm_provider",
]
