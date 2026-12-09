"""The registry itself: one process-wide map from a capability name to its live object."""

from __future__ import annotations

from typing import Optional

# name -> the object its provider published while enabled.
#
# NO LOCK, deliberately. ``provide``/``revoke`` run on the Qt main thread (plugin enable and
# disable) while ``lookup`` is called from non-Qt worker threads — an HTTP handler, say — but
# each of the three functions performs EXACTLY ONE dict operation, and a single dict
# get/setitem/pop is atomic in CPython (the GIL, and per-object locking in a free-threaded
# build). A reader therefore sees either the previous object or the new one, never a
# half-written map. A lock would only buy multi-key transactions, and nothing here reads two
# names as one.
_SERVICES: dict[str, object] = {}


def provide(name: str, service: object) -> None:
    """Publish ``service`` under ``name``, replacing any previous entry.

    Replacing rather than refusing a duplicate: a plugin re-enabled within one session must
    end up with ITS live object registered, not the dead one from the previous enable.
    """
    _SERVICES[name] = service


def revoke(name: str) -> None:
    """Withdraw ``name``'s service. Idempotent — revoking what was never provided is fine."""
    _SERVICES.pop(name, None)


def lookup(name: str) -> Optional[object]:
    """Return the object currently published under ``name``, or ``None`` when nobody is."""
    return _SERVICES.get(name)


def provided(prefix: str) -> dict[str, object]:
    """Every service published now whose name starts with ``prefix``, by that name.

    For a consumer that takes contributions from plugins it cannot name: Smart Notes offers
    every generation tool published under ``smart_notes.tool.`` without knowing who publishes
    them. A snapshot, taken with ONE ``dict`` copy so a concurrent provide or revoke is seen
    whole or not at all; a name revoked after the call is still in what it returned, so a caller
    looks it up again before using it when that matters.
    """
    return {
        name: service
        for name, service in _SERVICES.copy().items()
        if name.startswith(prefix)
    }
