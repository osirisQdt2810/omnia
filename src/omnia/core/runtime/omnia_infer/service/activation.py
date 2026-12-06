"""The process's one omnia-infer runtime, and what the profile opening does with it."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from omnia.core.logging import get_logger
from omnia.core.runtime.omnia_infer.endpoint_retirement import (
    RegisteredEndpointRetirement,
    StoredSettings,
)
from omnia.core.runtime.omnia_infer.service import runtime as runtime_module
from omnia.core.runtime.omnia_infer.service.runtime import OmniaInferRuntime
from omnia.core.runtime.omnia_infer.spec import LEGACY_NAME, NAME
from omnia.core.runtime.wakers import register_runtime_waker

if TYPE_CHECKING:
    from omnia.core.config.repository import ConfigRepository

_logger = get_logger("omnia_infer")

_runtime: OmniaInferRuntime | None = None
_runtime_guard = threading.Lock()


def default_runtime(repo: ConfigRepository) -> OmniaInferRuntime:
    """The process-wide runtime, bound to ``repo`` (the open profile's repository).

    One per process for the same reason as ``default_manager``: two would each own a state
    machine and an op lock, and an install in one would be invisible to a request's start in
    the other.
    """
    global _runtime
    with _runtime_guard:
        if _runtime is None:
            _runtime = OmniaInferRuntime(repo)
        else:
            _runtime.bind(repo)
        return _runtime


def activate(
    repo: ConfigRepository, stored: StoredSettings | None = None
) -> OmniaInferRuntime:
    """At profile open: bind the runtime, make it the waker, settle an old endpoint, start it.

    The runtime wakes every endpoint at its address; it is also registered under both runtime
    names, so an endpoint an older build registered (``omnia_infer``, or 0.3's ``omnia_llm``)
    wakes it too. That endpoint is settled once (:class:`RegisteredEndpointRetirement`):
    removed when no setting names it, else kept. ``stored`` reads the settings kept outside the
    repository's files (the collection's); without it nothing is removed. An omnia-llm install
    the learner kept is moved over in the background (then started, if it was running);
    otherwise the runtime resumes as left.
    """
    runtime = default_runtime(repo)
    register_runtime_waker(NAME, runtime)
    register_runtime_waker(LEGACY_NAME, runtime)
    try:
        RegisteredEndpointRetirement(repo, stored or (lambda: None)).run()
    # Boundary: profile open must go on; an endpoint left in place is asked about next time.
    except Exception:
        _logger.exception("omnia_infer: could not settle the endpoint it registered")
    if runtime.needs_move():
        runtime_module.in_background(runtime.migrate, "omnia-infer move")
    else:
        runtime.resume()
    return runtime
