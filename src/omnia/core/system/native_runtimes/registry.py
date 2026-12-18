"""The registry of native runtimes, by class (:func:`register_native_runtime`).

A runtime registers its class when its module is imported. Every lookup first imports the
runtimes Omnia ships (:data:`SHIPPED`), so asking is enough to find them all, in the same order
however the process started. One instance per runtime per process (:func:`native_runtime`), so
two callers never hold two state machines over one venv.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import importlib
import threading
from typing import TypeVar

from omnia.core.system.native_runtimes.contract import NativeRuntime

T = TypeVar("T", bound=type[NativeRuntime])

#: ``{name: runtime class}``, in registration order.
NATIVE_RUNTIMES: dict[str, type[NativeRuntime]] = {}

#: The modules of the runtimes Omnia ships, imported for their registration on first lookup.
SHIPPED = (
    "omnia.core.system.native_runtimes.audio_codec",
    "omnia.core.system.native_runtimes.omnia_infer",
)

_instances: dict[str, NativeRuntime] = {}
_instances_guard = threading.Lock()


def register_native_runtime(cls: T) -> T:
    """Register ``cls`` under its :attr:`~NativeRuntime.name` (a class decorator).

    Registering the same class again is a no-op (import-order safe).

    Raises:
        ValueError: The class has no name, or another class already took it.
    """
    if not cls.name:
        raise ValueError(f"A native runtime needs a name: {cls.__name__}")
    existing = NATIVE_RUNTIMES.get(cls.name)
    if existing is not None and existing is not cls:
        raise ValueError(f"native runtime {cls.name!r} is already registered")
    NATIVE_RUNTIMES[cls.name] = cls
    return cls


def load_shipped() -> None:
    """Import every runtime Omnia ships, so each has registered (idempotent)."""
    for module in SHIPPED:
        importlib.import_module(module)


def native_runtime(name: str) -> NativeRuntime | None:
    """The process's one instance of the runtime ``name``, made on first use; None if unknown."""
    load_shipped()
    cls = NATIVE_RUNTIMES.get(name)
    if cls is None:
        return None
    with _instances_guard:
        instance = _instances.get(name)
        if instance is None:
            instance = _instances[name] = cls()
        return instance


def available_native_runtimes() -> list[type[NativeRuntime]]:
    """Every registered runtime class, sorted by name (a stable order for the GUI)."""
    load_shipped()
    return sorted(NATIVE_RUNTIMES.values(), key=lambda cls: cls.name)


def native_runtimes_by_section() -> dict[str, list[type[NativeRuntime]]]:
    """The registered runtime classes by section: sections sorted, then names within each."""
    grouped: dict[str, list[type[NativeRuntime]]] = {}
    for cls in available_native_runtimes():
        grouped.setdefault(cls.section, []).append(cls)
    return {section: grouped[section] for section in sorted(grouped)}
