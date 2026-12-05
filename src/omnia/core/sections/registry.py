"""The registry of settings sections, keyed by group (:func:`register_section`)."""

from __future__ import annotations

from omnia.core.sections.section import Section

#: ``{group: Section subclass}``, in registration order.
SECTION_REGISTRY: dict[str, type[Section]] = {}


def register_section(cls: type[Section]) -> type[Section]:
    """Register ``cls`` under its :attr:`~Section.group` (a class decorator).

    Raises:
        ValueError: The group is empty, or another section already registered it.
    """
    if not cls.group:
        raise ValueError(f"A section needs a group: {cls.__name__}")
    if cls.group in SECTION_REGISTRY:
        raise ValueError(f"Duplicate section group: {cls.group!r}")
    SECTION_REGISTRY[cls.group] = cls
    return cls


def registered_sections() -> dict[str, type[Section]]:
    """Every registered section by group (a copy, in registration order)."""
    return dict(SECTION_REGISTRY)
