"""omnia-llm as Omnia's managed local model runtime (ADR-049).

Installed from AI settings → Native runtimes on the learner's click, served at once, given a key
Omnia generates and registered as an ordinary endpoint (``runtime = "omnia_llm"``), so every AI
feature can use a local model with no new provider code. Importing this package registers the
``omnia_llm`` native runtime; the add-on's profile-open hook calls :func:`activate`, which makes
the runtime the endpoint's waker and starts the gateway if the learner left it running.

* :mod:`.spec` — the pinned release and the serve command;
* :mod:`.settings` — :class:`OmniaLlmSettings`, ``machine.toml [omnia_llm]``;
* :mod:`.capabilities` — :class:`ServerCapabilities`, the machine's CPU/GPU modes and models;
* :mod:`.setup_state` — :class:`OmniaLlmSetup`, the row's state machine;
* :mod:`.endpoint_link` — :class:`OmniaLlmEndpointLink`, the registered endpoint;
* :mod:`.service` — :class:`OmniaLlmRuntime`, the facade every caller uses;
* :mod:`.tools` — the omnia-llm command line, the install pipeline, ports, leftover engines.

Pure: no ``aqt``/``anki`` at import.
"""

from __future__ import annotations

from omnia.core.runtime.omnia_llm.capabilities import (
    ModeSupport,
    RecommendedModel,
    ServerCapabilities,
)
from omnia.core.runtime.omnia_llm.endpoint_link import OmniaLlmEndpointLink
from omnia.core.runtime.omnia_llm.service import (
    NOT_INSTALLED_MESSAGE,
    STOPPED_MESSAGE,
    OmniaLlmRuntime,
    RuntimeStatus,
    activate,
    default_runtime,
    in_background,
)
from omnia.core.runtime.omnia_llm.settings import OmniaLlmChoice, OmniaLlmSettings
from omnia.core.runtime.omnia_llm.setup_state import (
    Failure,
    InvalidTransition,
    OmniaLlmSetup,
    SetupState,
)
from omnia.core.runtime.omnia_llm.spec import NAME, SPEC, VERSION

__all__ = [
    "NAME",
    "NOT_INSTALLED_MESSAGE",
    "SPEC",
    "STOPPED_MESSAGE",
    "VERSION",
    "Failure",
    "InvalidTransition",
    "ModeSupport",
    "OmniaLlmChoice",
    "OmniaLlmEndpointLink",
    "OmniaLlmRuntime",
    "OmniaLlmSettings",
    "OmniaLlmSetup",
    "RecommendedModel",
    "RuntimeStatus",
    "ServerCapabilities",
    "SetupState",
    "activate",
    "default_runtime",
    "in_background",
]
