"""The process's one omnia-infer runtime, and what the profile opening does with it."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from omnia.core.components.logs import get_logger
from omnia.core.system.native_runtimes.omnia_infer.control import (
    facade as runtime_module,
)
from omnia.core.system.native_runtimes.omnia_infer.control.facade import (
    OmniaInferRuntime,
)
from omnia.core.system.native_runtimes.omnia_infer.runtime_key import RuntimeKey
from omnia.core.system.native_runtimes.omnia_infer.spec import LEGACY_NAME, NAME
from omnia.core.system.native_runtimes.registry import native_runtime
from omnia.core.system.native_runtimes.wakers import register_runtime_waker

if TYPE_CHECKING:
    from omnia.core.components.config.repository import ConfigRepository

_logger = get_logger("omnia_infer")


def default_runtime(repo: ConfigRepository) -> OmniaInferRuntime:
    """The process-wide runtime (the registry's one instance), bound to ``repo``.

    One per process for the same reason as ``default_manager``: two would each own a state
    machine and an op lock, and an install in one would be invisible to a request's start in
    the other.
    """
    runtime = cast(OmniaInferRuntime, native_runtime(NAME))
    runtime.bind(repo)
    return runtime


def activate(repo: ConfigRepository) -> OmniaInferRuntime:
    """At profile open: bind the runtime, make it the waker, keep its key, start it if meant to.

    The runtime wakes every endpoint at its address; it is also registered under both runtime
    names, so an endpoint an older build registered (``omnia_infer``, or 0.3's ``omnia_llm``)
    wakes it too. That endpoint is no longer created or updated (ADR-068): it stays an ordinary
    endpoint the learner may delete in Keys, so its key is copied to the runtime's own secret
    first, and deleting it never loses the key. An omnia-llm install the learner kept is moved
    over in the background (then started, if it was running); otherwise the runtime resumes as
    left.
    """
    runtime = default_runtime(repo)
    register_runtime_waker(NAME, runtime)
    register_runtime_waker(LEGACY_NAME, runtime)
    try:
        RuntimeKey(repo).keep_registered()
    # Boundary: profile open must go on; the key is copied at the next profile open.
    except Exception:
        _logger.exception("omnia_infer: could not keep the registered endpoint's key")
    if runtime.needs_move():
        runtime_module.in_background(runtime.migrate, "omnia-infer move")
    else:
        runtime.resume()
    return runtime
