"""Who starts a local runtime when a request needs it: one waker per runtime name.

An endpoint the learner's own machine serves through a managed runtime (omnia-infer, ADR-049)
names that runtime in its settings (``[llm.custom.<label>].runtime``). The provider hub wraps
providers built for such an endpoint so that every call first asks the runtime's waker to make
sure the server is up (:class:`~omnia.core.providers.endpoints.waking.RuntimeWakingLLMProvider`).

The waker, not the hub, owns the rule of WHEN that is allowed: omnia-infer starts only when the
learner left it running, and refuses with a "press Restart" error when they stopped it. The hub
knows nothing of that rule, and this registry is how the two meet without the provider layer
importing a runtime.

A runtime registers its waker once it can act — omnia-infer does it when a profile opens and its
settings are reachable — so an endpoint whose runtime registered none (a test, a build without
it) is simply used as it is. Pure: no ``aqt``/``anki``, no provider imports.
"""

from __future__ import annotations

import threading
from typing import Protocol, runtime_checkable


@runtime_checkable
class RuntimeWaker(Protocol):
    """Makes sure a runtime's server is up before a request is sent to it."""

    def wake(self) -> None:
        """Return once the server can take a request; start it first when that is allowed.

        Runs on the calling (worker) thread and may block for as long as a start takes. Never
        called on the Qt main thread.

        Raises:
            ProviderError: The runtime may not be started now (the learner stopped it, or it is
                not installed), or it did not start; the message says what to do.
        """
        ...


#: The registered wakers, keyed by runtime name (``"omnia_infer"``). Guarded by ``_lock``: the
#: hub reads it from generation threads while a profile open replaces an entry.
RUNTIME_WAKERS: dict[str, RuntimeWaker] = {}
_lock = threading.Lock()


def register_runtime_waker(name: str, waker: RuntimeWaker) -> None:
    """Make ``waker`` the one asked before every request to an endpoint of runtime ``name``.

    Replaces any earlier one: a profile reopened builds its runtime against the new profile's
    repository, and the old waker must not keep answering.
    """
    with _lock:
        RUNTIME_WAKERS[name] = waker


def unregister_runtime_waker(name: str) -> None:
    """Forget runtime ``name``'s waker (its endpoint is then used as it is)."""
    with _lock:
        RUNTIME_WAKERS.pop(name, None)


def runtime_waker(name: str) -> RuntimeWaker | None:
    """The waker registered for runtime ``name``, or None when there is none."""
    if not name:
        return None
    with _lock:
        return RUNTIME_WAKERS.get(name)
