"""Sample-feature self-registration (plugin-local, like Note Maintenance's tasks).

A sample feature registers itself with :func:`register_sample_feature` when its module is
imported (``features/__init__`` imports each one). It is deliberately NOT a feature plugin: it
has no switch of its own and no card, and runs only on the note types it is enabled for
(ADR-040). Its id must therefore never be a plugin's too, since both name a config section and a
``pycmd`` namespace. Pure module: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Callable

from omnia.core.registry import COMPONENT_REGISTRY, RESERVED_IDS
from omnia.plugins.samples.sample_library.features.base import SampleFeature

#: feature id -> feature class, in registration order (the library lists them this way).
SAMPLE_FEATURE_REGISTRY: dict[str, type[SampleFeature]] = {}


def register_sample_feature(
    feature_id: str,
) -> Callable[[type[SampleFeature]], type[SampleFeature]]:
    """Register a :class:`SampleFeature` subclass under ``feature_id``.

    Args:
        feature_id: Unique, stable identifier (snake_case): the feature's config section, card
            slot id and ``pycmd`` namespace.

    Returns:
        A class decorator that records the class and stamps ``cls.id``.

    Raises:
        ValueError: If ``feature_id`` is empty, reserved by a core seam, a plugin's id, or
            already bound to another class.
    """
    if not feature_id:
        raise ValueError("feature_id must be a non-empty string")
    if feature_id in RESERVED_IDS:
        raise ValueError(f"Reserved id (a core seam's): {feature_id!r}")

    def decorator(cls: type[SampleFeature]) -> type[SampleFeature]:
        if feature_id in COMPONENT_REGISTRY:
            raise ValueError(f"A plugin already uses the id: {feature_id!r}")
        existing = SAMPLE_FEATURE_REGISTRY.get(feature_id)
        if existing is not None and existing is not cls:
            raise ValueError(f"Duplicate sample feature id: {feature_id!r}")
        cls.id = feature_id
        SAMPLE_FEATURE_REGISTRY[feature_id] = cls
        return cls

    return decorator


def registered_sample_features() -> dict[str, type[SampleFeature]]:
    """Return the registry mapping (a copy, in registration order)."""
    return dict(SAMPLE_FEATURE_REGISTRY)
