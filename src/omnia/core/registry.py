"""Feature-plugin registry.

A feature registers itself with the :func:`register` decorator at import time. The
:class:`~omnia.core.manager.PluginManager` later reads :data:`FEATURE_REGISTRY` to know
which plugins exist. Pure module — no Anki imports.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from omnia.core.plugin import FeaturePlugin

# Ordered by registration so the settings UI lists plugins deterministically.
FEATURE_REGISTRY: dict[str, type[FeaturePlugin]] = {}

#: Ids no plugin may take: the ``pycmd`` router namespaces of core seams (the bottom bar's,
#: ``core/reviewer/bottom_bar.NAMESPACE``, and voice input's,
#: ``core/reviewer/voice_input.NAMESPACE``). A plugin under one would share the seam's handlers,
#: and its ``ctx.web.remove(id)`` on disable would remove the seam's along with its own. Also
#: the ids of Omnia's own AI consumers (``core/providers/presets.OMNIA_AI_CONSUMERS``, ADR-048): a
#: plugin under one would share its stored model choices.
RESERVED_IDS = frozenset({"bottom_bar", "voice_input", "assistant"})


def register(plugin_id: str) -> Callable[[type[FeaturePlugin]], type[FeaturePlugin]]:
    """Register a :class:`FeaturePlugin` subclass under ``plugin_id``.

    Args:
        plugin_id: Unique, stable identifier (snake_case) — also the config namespace key.

    Returns:
        A class decorator that records the class and stamps ``cls.id``.

    Raises:
        ValueError: If ``plugin_id`` is empty, reserved (:data:`RESERVED_IDS`) or already
            registered.
    """
    if not plugin_id:
        raise ValueError("plugin_id must be a non-empty string")
    if plugin_id in RESERVED_IDS:
        raise ValueError(
            f"Reserved plugin id (a core seam's or Omnia's): {plugin_id!r}"
        )

    def decorator(cls: type[FeaturePlugin]) -> type[FeaturePlugin]:
        if plugin_id in FEATURE_REGISTRY:
            raise ValueError(f"Duplicate plugin id: {plugin_id!r}")
        cls.id = plugin_id
        FEATURE_REGISTRY[plugin_id] = cls
        return cls

    return decorator


def get_registered() -> dict[str, type[FeaturePlugin]]:
    """Return the registry mapping (a copy, in registration order)."""
    return dict(FEATURE_REGISTRY)
