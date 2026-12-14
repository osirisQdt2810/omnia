"""The model review sources, one per provider, each its own review-chain entry.

- ``gemini``: :class:`GeminiSource` (Gemini Flash, AI Studio's free tier).
- ``groq``: :class:`GroqSource` (``openai/gpt-oss-120b``).
- ``openrouter``: :class:`OpenRouterSource` (a ``:free`` model).

Each carries its endpoint, default model, key variable, budgets (context and tokens a minute)
and quirks, and its own :class:`~review_gate.findings.parser.FindingParser` subclass (its answer
shape and severity words); the shared work is :class:`~review_gate.sources.models.base.ModelSource`. Adding a provider
is one ``@register`` module here: the registry discovers it.
"""

from __future__ import annotations

from review_gate.sources.models.base import ModelSource
from review_gate.sources.registry import REGISTRY

#: Every registered model review source, by chain-entry name (discovered, never listed;
#: read when used, so it is complete whatever imported this package first).
SOURCES = REGISTRY.kind(ModelSource)
