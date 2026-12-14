"""The model review sources, one per provider, each its own review-chain entry.

- ``gemini``: :class:`GeminiSource` (Gemini Flash, AI Studio's free tier).
- ``groq``: :class:`GroqSource` (``openai/gpt-oss-120b``).
- ``openrouter``: :class:`OpenRouterSource` (a ``:free`` model).

Each carries its endpoint, default model, key variable, budgets (context and tokens a minute)
and quirks, and its own :class:`~review_gate.llm.findings.FindingParser` subclass (its answer
shape and severity words); the shared work is :class:`~review_gate.llm.source.LlmReviewSource`. Adding a provider
is one module here and one entry in :data:`SOURCES`.
"""

from __future__ import annotations

from review_gate.llm.providers.gemini import GeminiSource
from review_gate.llm.providers.groq import GroqSource
from review_gate.llm.providers.openrouter import OpenRouterSource
from review_gate.llm.source import LlmReviewSource

#: Every model review source, by chain-entry name.
SOURCES: dict[str, type[LlmReviewSource]] = {
    source.NAME: source for source in (GeminiSource, GroqSource, OpenRouterSource)
}
