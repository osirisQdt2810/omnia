"""Sentence vectors: the one interface a feature needs to compare texts by meaning.

Not a provider KIND (no registry, no settings): there is one implementation today, the local
``speech`` runtime's (:class:`omnia.core.runtime.speech.sidecar.LocalEmbedder`), handed out by
:meth:`omnia.core.providers.ProviderHub.embedder`. A feature depends on this Protocol, so a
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
