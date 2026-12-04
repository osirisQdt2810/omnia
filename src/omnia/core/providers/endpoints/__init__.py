"""Talking to an endpoint, shared by every provider kind that needs it.

* :mod:`.openai_family` — the OpenAI-compatible family's base URLs, one table for LLM, TTS and
  STT;
* :mod:`.server_control` — remote control of a self-hosted endpoint (free its GPU, keep-alive);
* :mod:`.token_source` — Vertex AI access-token strategies (static, service account);
* :mod:`.waking` — the provider of an endpoint a local runtime serves, woken before each call.
"""

from __future__ import annotations

from omnia.core.providers.endpoints.openai_family import (
    OPENAI_FAMILY_BASE_URLS,
    openai_family_base_url,
    require_base_url,
    with_api_path,
)
from omnia.core.providers.endpoints.server_control import (
    RemoteControlUnsupportedError,
    ServerControl,
    ServerSettings,
)
from omnia.core.providers.endpoints.token_source import (
    ServiceAccountSigner,
    ServiceAccountTokenSource,
    StaticTokenSource,
    TokenSource,
    resolve_token_source,
    service_account_project,
)
from omnia.core.providers.endpoints.waking import RuntimeWakingLLMProvider

__all__ = [
    "OPENAI_FAMILY_BASE_URLS",
    "RemoteControlUnsupportedError",
    "RuntimeWakingLLMProvider",
    "ServerControl",
    "ServerSettings",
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
