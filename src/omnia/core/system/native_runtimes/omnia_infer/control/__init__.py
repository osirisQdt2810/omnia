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

**The lifecycle rule (ADR-049) is enforced in ``facade``, nowhere else:**

* Only Stop writes ``desired = stopped``; only Install and Restart write ``running``. A
  request to a stopped runtime fails with "press Restart" and starts nothing.
* :meth:`status` (all opening AI settings or the row calls) never starts, stops or restarts.
* With ``desired = running`` and no gateway (Anki just opened, or it crashed), a request
  (:meth:`wake`) or the profile opening (:meth:`resume`) starts it; quitting Anki ends it
  (``--exit-with-stdin``, ``shutdown_all``) and writes nothing.

**Threads.** Every operation but :meth:`status`, :meth:`cancel` and :meth:`endpoint` blocks:
callers run them off the Qt thread (:func:`in_background`). The tracker's lock is held for an
instant; ``_op_lock`` serialises all that touches the process or the home (a start waits for an
install). :class:`~.gateway_probe.GatewayProbe` says whose a port is.

**The key** (``secrets.token_urlsafe``) reaches omnia-infer on stdin only and is kept only in
the secrets store (:class:`~..runtime_key.RuntimeKey`; an Uninstall leaves it), never logged or
on a command line, masked in the row's log. After every start and New key, the endpoints holding
it follow where it serves (:meth:`ServedEndpoints.follow`).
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
