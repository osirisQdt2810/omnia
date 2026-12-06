"""omnia-infer as Omnia's managed local model runtime (ADR-049).

Installed from AI settings → Native runtimes on the learner's click, served at once, given a key
Omnia generates and registered as an ordinary endpoint (``runtime = "omnia_infer"``), so every AI
feature can use a local model with no new provider code. Importing this package registers the
``omnia_infer`` native runtime; the add-on's profile-open hook calls :func:`activate`, which makes
the runtime the endpoint's waker and starts the gateway if the learner left it running.

* :mod:`.spec` — the pinned release and the serve command;
* :mod:`.settings` — :class:`OmniaInferSettings`, ``machine.toml [omnia_infer]``;
* :mod:`.report` — :class:`ServerCapabilities` and :class:`SetupJobStatus`, what the server
  reports about itself and its setup jobs;
* :mod:`.setup_state` — :class:`OmniaInferSetup`, the row's state machine;
* :mod:`.endpoint_link` — :class:`OmniaInferEndpointLink`, the registered endpoint;
* :mod:`.service` — :class:`OmniaInferRuntime`, the facade every caller uses;
* :mod:`.tools` — the omnia-infer command line, the install pipeline, ports, leftover engines.

Pure: no ``aqt``/``anki`` at import.

Modules:

- ``endpoint_link``: The endpoint omnia-infer is reached through: registered once, kept up to
  date, never duplicated.
- ``service``: the runtime facade — :class:`OmniaInferRuntime` (status, install, Restart, Stop,
  New key, uninstall, wake), the process's one instance, the row's state and its probe.
- ``settings``: omnia-infer's per-machine settings: ``machine.toml [omnia_infer]`` (port,
  desired).
- ``setup_state``: The omnia-infer row's state machine: which state it is in, and which buttons
  it shows.
- ``spec``: The omnia-infer runtime's declaration: its pinned release, how it serves, and its
  token name.
"""

from __future__ import annotations

from omnia.core.runtime.omnia_infer.endpoint_link import OmniaInferEndpointLink
from omnia.core.runtime.omnia_infer.report import (
    ModeSupport,
    RecommendedModel,
    ServedSelection,
    ServerCapabilities,
    SetupJobStatus,
    setup_error_text,
)
from omnia.core.runtime.omnia_infer.service import (
    NOT_INSTALLED_MESSAGE,
    STOPPED_MESSAGE,
    OmniaInferRuntime,
    RuntimeStatus,
    activate,
    default_runtime,
    in_background,
)
from omnia.core.runtime.omnia_infer.settings import OmniaInferChoice, OmniaInferSettings
from omnia.core.runtime.omnia_infer.setup_state import (
    Failure,
    InvalidTransition,
    OmniaInferSetup,
    SetupState,
)
from omnia.core.runtime.omnia_infer.spec import NAME, SPEC, VERSION

__all__ = [
    "NAME",
    "NOT_INSTALLED_MESSAGE",
    "SPEC",
    "STOPPED_MESSAGE",
    "VERSION",
    "Failure",
    "InvalidTransition",
    "ModeSupport",
    "OmniaInferChoice",
    "OmniaInferEndpointLink",
    "OmniaInferRuntime",
    "OmniaInferSettings",
    "OmniaInferSetup",
    "RecommendedModel",
    "RuntimeStatus",
    "ServedSelection",
    "ServerCapabilities",
    "SetupJobStatus",
    "SetupState",
    "activate",
    "default_runtime",
    "in_background",
    "setup_error_text",
]
