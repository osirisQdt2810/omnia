"""The omnia-infer runtime facade (ADR-049, ADR-061): one per Anki process, and its parts.

- ``facade``: :class:`OmniaInferRuntime`, status, install, Update, Restart, Stop, New key,
  uninstall and wake — the lifecycle rule, enforced in one place.
- ``background``: :func:`in_background`, an operation on a daemon thread of its own.
- ``activation``: :func:`default_runtime`, the process's one runtime, and :func:`activate`,
  what the profile opening does with it.
- ``row_state``: :class:`SetupTracker`, the state machine and its lock, and
  :class:`RuntimeStatus`, what the row shows.
- ``gateway_probe``: :class:`GatewayProbe`, whether a port's gateway is omnia-infer and takes
  our key.
- ``logs``: :class:`RuntimeLogs`, what Show log shows, the key masked.
- ``messages``: what the runtime tells the learner — its refusals and failures, EN and VI.
"""

from __future__ import annotations

from omnia.core.system.native_runtimes.omnia_infer.control.background import (
    in_background,
)
from omnia.core.system.native_runtimes.omnia_infer.control.facade import (
    OmniaInferRuntime,
)
from omnia.core.system.native_runtimes.omnia_infer.control.messages import (
    NOT_INSTALLED_MESSAGE,
    STOPPED_MESSAGE,
)
from omnia.core.system.native_runtimes.omnia_infer.control.row_state import (
    UPDATE_NEEDED,
    RuntimeStatus,
)

from omnia.core.system.native_runtimes.omnia_infer.control.activation import (  # isort: skip
    activate,
    default_runtime,
)

__all__ = [
    "NOT_INSTALLED_MESSAGE",
    "STOPPED_MESSAGE",
    "UPDATE_NEEDED",
    "OmniaInferRuntime",
    "RuntimeStatus",
    "activate",
    "default_runtime",
    "in_background",
]
