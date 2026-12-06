"""Talking to an endpoint, shared by every provider kind that needs it.

* :mod:`.openai_family` — the OpenAI-compatible family's base URLs, one table for LLM, TTS and
  STT;
* :mod:`.model_listing` — :class:`EndpointModelLister`, what an endpoint serves for a kind, asked
  of the endpoint itself (omnia-infer's catalog, else its model list);
* :mod:`.server_control` — remote control of a self-hosted endpoint (free its GPU, keep-alive,
  its mode and models through the setup API);
* :mod:`.mode_switch` — :class:`EndpointModeSwitch`, an endpoint asked to serve a chosen model in
  the mode the choice names (or why it cannot);
* :mod:`.token_source` — Vertex AI access-token strategies (static, service account);
* :mod:`.waking` — the provider of an endpoint a local runtime serves, woken before each call;
* :mod:`.waking_stt` — the same for its speech recognition.

Modules:

- ``model_listing``: What one of the user's endpoints serves for a kind of AI work, asked of the
  endpoint itself.
- ``mode_switch``: Making an endpoint serve a model in the mode a choice names, or saying why it
  cannot.
- ``openai_family``: Base URLs for the OpenAI-compatible family — one table, shared by every
  provider kind.
- ``server_control``: Remote control of a self-hosted endpoint: free its GPU now, set how long a
  model stays, and choose its mode and models.
- ``token_source``: Vertex AI access-token acquisition — a Strategy pattern.
- ``waking``: A provider for an endpoint a local runtime serves: it wakes the runtime before
  each call.
- ``waking_stt``: A speech-to-text provider for an endpoint a local runtime serves, woken before
  each call.
"""

from __future__ import annotations

from omnia.core.providers.endpoints.mode_switch import EndpointModeSwitch, ModeAnswer
from omnia.core.providers.endpoints.model_listing import (
    EndpointModelLister,
    ModelFacts,
    ModelList,
    ModeOption,
)
from omnia.core.providers.endpoints.openai_family import (
    OPENAI_FAMILY_BASE_URLS,
    openai_family_base_url,
    require_base_url,
    with_api_path,
)
from omnia.core.providers.endpoints.server_control import (
    RemoteControlUnsupportedError,
    ServerControl,
    ServerRefusedError,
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
from omnia.core.providers.endpoints.waking_stt import RuntimeWakingSTTProvider

__all__ = [
    "OPENAI_FAMILY_BASE_URLS",
    "EndpointModeSwitch",
    "EndpointModelLister",
    "ModeAnswer",
    "ModeOption",
    "ModelFacts",
    "ModelList",
    "RemoteControlUnsupportedError",
    "RuntimeWakingLLMProvider",
    "RuntimeWakingSTTProvider",
    "ServerControl",
    "ServerRefusedError",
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
