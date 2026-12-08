"""``InferEmbedder``: sentence embeddings over an omnia-infer-compatible endpoint's ``/v1/embeddings``.

Replaces the 0.5 local ``speech`` sidecar's embedder (§5.1: ``all-minilm-l6-v2`` now runs in
omnia-infer). Implements the :class:`~omnia.core.intelligence.providers.embedding.Embedder` Protocol, built by
:meth:`~omnia.core.intelligence.providers.hub.ProviderHub.embedder` from ``[embeddings]`` (ADR-071).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.language.i18n import Text
from omnia.core.system.network.transport import HttpClient

logger = get_logger(__name__)

#: Said when the config names no sentence-embedding model (nothing chosen, D2: no implicit local
#: provider — there is no default to fall back to beyond this computer's own omnia-infer).
_NO_MODEL = Text(
    "No sentence-embedding model is chosen: pick one for the endpoint in AI settings → 🔑 Keys, "
    "or install omnia-infer on this computer under AI settings → Native runtimes.",
    "Chưa chọn model nhúng câu (sentence embedding): hãy chọn cho endpoint trong Cài đặt AI → 🔑 Key, hoặc cài "
    "omnia-infer trên máy này trong Cài đặt AI → Runtime cục bộ.",
)
#: Said when the endpoint answers that it does not serve the configured model (it was removed,
#: or never picked there — D7: Omnia only picks among what the endpoint already offers).
_NOT_SERVED = Text(
    "This endpoint does not serve {model}: pick it on the endpoint in AI settings → 🔑 Keys.",
    "Endpoint này không chạy {model}: hãy chọn model đó cho endpoint trong Cài đặt AI → 🔑 Key.",
)
#: Said when the endpoint's answer has fewer vectors than texts sent: a missing one must never
#: silently become a zero vector (indistinguishable downstream from a genuine embedding).
_INCOMPLETE = Text(
    "The endpoint answered with fewer sentence embeddings than texts sent.",
    "Endpoint trả về ít embedding câu hơn số văn bản đã gửi.",
)


class InferEmbedder:
    """Turns texts into vectors through one endpoint's ``/v1/embeddings``.

    Args:
        config: The flattened ``[embeddings]`` config (:meth:`~omnia.core.intelligence.providers.hub.
            provider_configs.ProviderConfigs.embeddings_config`): ``base_url``, ``api_key``,
            ``runtime``, ``model``, ``mode``.
        factory: Builds the endpoint's clients (DIP; tests inject a fake one).
        http: An HTTP client for the default factory (ignored when ``factory`` is given).
    """

    def __init__(
        self,
        config: Mapping[str, Any],
        factory: Optional[InferClientFactory] = None,
        http: Optional[HttpClient] = None,
    ) -> None:
        self._config = dict(config)
        self._factory = factory or InferClientFactory(http)

    def embed(self, texts: list[str]) -> list[list[float]]:
        from omnia.core.intelligence.providers.infer.contract import (
            EmbeddingRequest,
            ErrorCode,
            InferError,
        )

        model = str(self._config.get("model", "") or "")
        if not model:
            raise ProviderError(_NO_MODEL)
        client = self._factory.client(self._config)
        try:
            result = client.embed(EmbeddingRequest(model=model, input=list(texts)))
        except InferError as exc:
            if exc.code in (ErrorCode.MODEL_NOT_SERVED, ErrorCode.UNKNOWN_MODEL):
                raise ProviderError(_NOT_SERVED.format(model=model)) from exc
            from omnia.core.system.native_runtimes.omnia_infer.report import (
                refusal_text,
            )

            # Omnia's words for the code, never the server's sentence (D6).
            raise ProviderError(refusal_text(exc.code), status_code=exc.status) from exc
        by_index = {item.index: list(item.embedding) for item in result.data}
        if any(i not in by_index for i in range(len(texts))):
            raise ProviderError(_INCOMPLETE)
        return [by_index[i] for i in range(len(texts))]

    def pending_download(self) -> str:
        """What picking this model on the endpoint would still fetch (weights only, D4).

        Best-effort: an endpoint that cannot be asked (not reachable, an older server) says
        nothing rather than failing the caller that is only deciding whether to warn first.
        Asked through :class:`InferAdmin`, so an older server is never sent ``/admin``.
        """
        from omnia.core.intelligence.providers.infer.admin import InferAdmin

        model = str(self._config.get("model", "") or "")
        if not model:
            return ""
        try:
            listing = InferAdmin(factory=self._factory).models(
                self._config,
                kind="embeddings",
                mode=str(self._config.get("mode", "") or ""),
            )
        except Exception:  # boundary: a status line must not fail the caller
            logger.exception(
                "infer: could not read the embeddings model's weights state"
            )
            return ""
        entry = next((m for m in listing.models if m.id == model), None)
        if entry is None:
            return ""
        state = next(iter(entry.modes.values()), None)
        if state is None or state.weights == "present":
            return ""
        return f"~{state.weights_mib} MB" if state.weights_mib else ""
