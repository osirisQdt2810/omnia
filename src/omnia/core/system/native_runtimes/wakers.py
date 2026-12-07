"""Who starts a local runtime when a request needs it: one waker per runtime name.

An endpoint served by a runtime Omnia manages on this computer (omnia-infer, ADR-049) is found
in one of two ways: it points at the address the runtime serves on (the learner added it in
Keys with the address the runtime's row shows, ADR-068), or, on an endpoint an older build
registered, it names the runtime (``[llm.custom.<label>].runtime``). The provider hub wraps
providers built for such an endpoint so that every call first asks the runtime's waker to make
sure the server is up (:class:`~omnia.core.intelligence.providers.endpoints.waking.RuntimeWakingLLMProvider`).

The waker, not the hub, owns the rule of WHEN that is allowed: omnia-infer starts only when the
learner left it running, and refuses with a "press Restart" error when they stopped it. The hub
knows nothing of that rule, and this registry is how the two meet without the provider layer
importing a runtime: :func:`endpoint_waker` asks each registered waker that can say which
addresses it serves (:class:`ServingWaker`).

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


@runtime_checkable
class ServingWaker(RuntimeWaker, Protocol):
    """A waker that can also say whether an endpoint's address is its runtime's."""

    def serves(self, base_url: str) -> bool:
        """Whether a request to ``base_url`` reaches this runtime (cheap: no network)."""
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


def endpoint_waker(runtime: str, base_url: str) -> RuntimeWaker | None:
    """The waker to ask before a request to an endpoint, or None to use it as it is.

    The runtime the endpoint names (an older build's registered endpoint) wins; otherwise the
    first registered waker that serves ``base_url``.
    """
    named = runtime_waker(runtime)
    if named is not None or not base_url:
        return named
    with _lock:
        wakers = list(RUNTIME_WAKERS.values())
    for waker in wakers:
        if isinstance(waker, ServingWaker) and waker.serves(base_url):
            return waker
    return None
