"""Sentence embedding: the one interface a feature needs to compare texts by meaning.

Not a provider KIND (no registry, no settings): there is one implementation today, an
omnia-infer-compatible endpoint's ``/v1/embeddings``
(:class:`~omnia.core.intelligence.providers.infer.embedder.InferEmbedder`, ADR-071), handed out by
:meth:`omnia.core.intelligence.providers.ProviderHub.embedder`. A feature depends on this Protocol, so a
test passes a fake and a second implementation would change no feature code. Pure module.
"""

from __future__ import annotations

from typing import Protocol


class Embedder(Protocol):
    """Turns texts into vectors, one per text, in order."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text.

        Raises:
            ProviderError: When the engine is unavailable.
        """
        ...

    def pending_download(self) -> str:
        """What the next call downloads before it can answer, or ``""``."""
        ...
