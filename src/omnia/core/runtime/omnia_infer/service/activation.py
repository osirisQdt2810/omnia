"""The process's one omnia-infer runtime, and what the profile opening does with it."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from omnia.core.logging import get_logger
from omnia.core.runtime.omnia_infer.endpoint_link import OmniaInferEndpointLink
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


def activate(repo: ConfigRepository) -> OmniaInferRuntime:
    """At profile open: bind the runtime, make it the endpoint's waker, start it if meant to.

    The waker answers for both runtime names, so an endpoint omnia-llm 0.3 registered wakes the
    gateway before it is relinked. An omnia-llm install the learner kept is moved over in the
    background (then started, if it was running); otherwise the runtime resumes as left.
    """
    runtime = default_runtime(repo)
    register_runtime_waker(NAME, runtime)
    register_runtime_waker(LEGACY_NAME, runtime)
    try:
        OmniaInferEndpointLink(repo).migrate()
    # Boundary: profile open must go on; the endpoint is relinked at the next start anyway.
    except Exception:
        _logger.exception(
            "omnia_infer: could not bring omnia-llm's endpoint up to date"
        )
    if runtime.needs_move():
        runtime_module.in_background(runtime.migrate, "omnia-infer move")
    else:
        runtime.resume()
    return runtime
