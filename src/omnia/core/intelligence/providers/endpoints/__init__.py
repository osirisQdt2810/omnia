"""Talking to an endpoint, shared by every provider kind that needs it.

* :mod:`.model_listing` — :class:`EndpointModelLister`, what an endpoint has for a kind, asked
  of the endpoint itself (omnia-infer's installed models, else its model list);
* :mod:`.mode_header` — :class:`ModeHeader`, the ``X-Omnia-Mode`` header a request names its
  mode in;
* :mod:`.model_usages` — :class:`ModelUsages`, every place that uses one endpoint model, and
  what each falls back to once it is removed;
* :mod:`.waking` — the provider of an endpoint a local runtime serves, woken before each call;
* :mod:`.waking_stt` — the same for its speech recognition.

Modules:

- ``model_listing``: What one of the user's endpoints has for a kind of AI work, asked of the
  endpoint itself.
- ``mode_header``: The header an endpoint request names its mode in.
- ``model_usages``: Every place that uses one endpoint model, and what it falls back to.
- ``waking``: A provider for an endpoint a local runtime serves: it wakes the runtime before
  each call.
- ``waking_stt``: A speech-to-text provider for an endpoint a local runtime serves, woken before
  each call.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.endpoints.mode_header import ModeHeader
from omnia.core.intelligence.providers.endpoints.model_listing import (
    EndpointModelLister,
    ModelFacts,
    ModelList,
    ModeOption,
)
from omnia.core.intelligence.providers.endpoints.model_usages import ModelUsages
from omnia.core.intelligence.providers.endpoints.waking import RuntimeWakingLLMProvider
from omnia.core.intelligence.providers.endpoints.waking_stt import (
    RuntimeWakingSTTProvider,
)
from omnia.core.intelligence.providers.openai_family import (
    OPENAI_FAMILY_BASE_URLS,
    openai_family_base_url,
    require_base_url,
    with_api_path,
)
from omnia.core.intelligence.providers.token_source import (
    ServiceAccountSigner,
    ServiceAccountTokenSource,
    StaticTokenSource,
    TokenSource,
    resolve_token_source,
    service_account_project,
)

__all__ = [
    "OPENAI_FAMILY_BASE_URLS",
    "EndpointModelLister",
    "ModeHeader",
    "ModeOption",
    "ModelFacts",
    "ModelList",
    "ModelUsages",
    "RuntimeWakingLLMProvider",
    "RuntimeWakingSTTProvider",
    "ServiceAccountSigner",
    "ServiceAccountTokenSource",
    "StaticTokenSource",
    "TokenSource",
    "openai_family_base_url",
    "require_base_url",
    "resolve_token_source",
    "service_account_project",
    "with_api_path",
]
