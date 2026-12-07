"""The component registry: every feature, section setting and section facility, by id.

A component registers itself with the :func:`register` decorator at import time. The
:class:`~omnia.core.manager.PluginManager` later reads :data:`COMPONENT_REGISTRY` to know what
exists. One registry for every kind keeps one id namespace — the one config sections and
``pycmd`` routing share — and one activation order (ADR-063). Pure module — no Anki imports.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from omnia.core.plugin import Component, FeaturePlugin

C = TypeVar("C", bound="Component")

# Ordered by registration: the order components are activated in, and the settings UI lists
# them in.
COMPONENT_REGISTRY: dict[str, type[Component]] = {}

#: Ids no plugin may take: the ``pycmd`` router namespaces of core seams (the bottom bar's,
#: ``core/reviewer/bottom_bar.NAMESPACE``, and voice input's,
#: ``core/reviewer/voice_input.NAMESPACE``). A plugin under one would share the seam's handlers,
#: and its ``ctx.web.remove(id)`` on disable would remove the seam's along with its own. Also
#: the ids of Omnia's own AI consumers (``core/intelligence/providers/presets.OMNIA_AI_CONSUMERS``, ADR-048):
#: a plugin under one would share its stored model choices.
RESERVED_IDS = frozenset({"bottom_bar", "voice_input", "assistant"})


def register(component_id: str) -> Callable[[type[C]], type[C]]:
    """Register a :class:`~omnia.core.plugin.Component` subclass under ``component_id``.

    Args:
        component_id: Unique, stable identifier (snake_case) — also the config namespace key
            and the ``pycmd`` namespace (persisted, ADR-010).

    Returns:
        A class decorator that records the class and stamps ``cls.id``.

    Raises:
        ValueError: If ``component_id`` is empty, reserved (:data:`RESERVED_IDS`) or already
            registered.
    """
    if not component_id:
        raise ValueError("plugin_id must be a non-empty string")
    if component_id in RESERVED_IDS:
        raise ValueError(
            f"Reserved plugin id (a core seam's or Omnia's): {component_id!r}"
        )

    def decorator(cls: type[C]) -> type[C]:
        if component_id in COMPONENT_REGISTRY:
            raise ValueError(f"Duplicate plugin id: {component_id!r}")
        cls.id = component_id
        COMPONENT_REGISTRY[component_id] = cls
        return cls

    return decorator


def get_registered() -> dict[str, type[Component]]:
    """Return every registered component by id (a copy, in registration order)."""
    return dict(COMPONENT_REGISTRY)


def registered_features() -> dict[str, type[FeaturePlugin]]:
    """Return the registered :class:`~omnia.core.plugin.FeaturePlugin` s only, in order."""
    from omnia.core.plugin import FeaturePlugin

    return {
        component_id: cls
        for component_id, cls in COMPONENT_REGISTRY.items()
        if issubclass(cls, FeaturePlugin)
    }
