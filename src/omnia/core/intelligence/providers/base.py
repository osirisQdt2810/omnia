"""Kind-agnostic provider interface — what an LLM, a TTS engine (and a future kind) share.

The root of ``core/intelligence/providers`` holds only the pieces that do NOT belong to one kind: a
provider has a name, may or may not need credentials, and knows how to build itself from a
config dict. Each kind's ``contract.py`` subclasses :class:`ProviderBase` and adds what is
specific to it (``generate_text`` for LLM; ``synthesize``/``audio_ext``/voices for TTS).
:class:`Embedder` is the interface a feature needs to compare texts by meaning (sentence
embedding); it is not a provider kind with a registry, so it is a Protocol here rather than a
``ProviderBase`` subclass. Pure module — stdlib only, no Anki imports.
"""

from __future__ import annotations

from abc import ABC
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, ClassVar, Optional, Protocol

if TYPE_CHECKING:
    from omnia.core.system.network.transport import HttpClient


# B024: no abstract methods here on purpose — ``from_config`` must stay concrete (see below).
# ABC is still required: it supplies the ABCMeta metaclass that makes the ``@abstractmethod``
# declarations in the SUBCLASSES enforceable (``LLMProvider.generate_text``,
# ``TTSProvider.synthesize``). Drop it and an incomplete provider instantiates silently.
class ProviderBase(ABC):  # noqa: B024
    """A configurable provider: it has a name, may need credentials, builds from config."""

    # The provider CLASS name — the identity usage rows and the usage table join on. NOT the
    # registry key: one class may be registered under several config names (the openai family),
    # and every one of them reports this single name.
    name: str = ""
    # Whether this provider needs an API key / credentials to call. False for keyless /
    # offline / open-source providers that must run without any secret. The registry
    # partitions on it; the real-provider test markers derive from that partition.
    requires_api: bool = True
    # How a picker names each registry name this class serves (``"Gemini (Vertex)"``); a name
    # with none is shown as its id. Keyed by NAME, since one class may serve several (the openai
    # family). Display only (ADR-073: no source prefix any more — a provider is shown by its
    # own name; an endpoint of the user's own shows its label instead, never this).
    display_names: ClassVar[Mapping[str, str]] = {}

    @classmethod
    def from_config(
        cls, config: dict[str, Any], http: Optional[HttpClient] = None
    ) -> ProviderBase:
        """Build a configured instance from ``config`` (the registry's entry point).

        Each provider reads the keys it needs out of ``config`` and (where it does HTTP) wires
        in the injected ``http`` client. Deliberately NOT an ``@abstractmethod``: a class must
        be registrable before it implements this, and a provider that forgets it should fail
        loudly at BUILD time rather than at import time (an abstract method would break
        collection of every test that merely imports the package).

        Args:
            config: The provider's config subsection (already includes ``provider``).
            http: Optional HTTP client to inject.

        Returns:
            A ready-to-use provider instance.

        Raises:
            NotImplementedError: If the subclass does not override this.
        """
        raise NotImplementedError(f"{cls.__name__} must implement from_config()")


class Embedder(Protocol):
    """Turns texts into vectors, one per text, in order (sentence embedding).

    One implementation today, an omnia-infer-compatible endpoint's ``/v1/embeddings``
    (:class:`~omnia.core.intelligence.providers.infer.embedder.InferEmbedder`, ADR-071), handed
    out by :meth:`omnia.core.intelligence.providers.ProviderHub.embedder`. A feature depends on
    this Protocol, so a test passes a fake and a second implementation changes no feature code.
    """

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text.

        Raises:
            ProviderError: When the engine is unavailable.
        """
        ...

    def pending_download(self) -> str:
        """What the next call downloads before it can answer, or ``""``."""
        ...
