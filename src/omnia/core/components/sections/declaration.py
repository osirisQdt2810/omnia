"""One settings section's declaration (:class:`Section`), and the registry of sections.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import ClassVar


class Section:
    """A section of the settings window, declared by the plugin package that holds it.

    Subclassed once per ``plugins/<section>/__init__.py`` and registered with
    :func:`register_section`. Ids are named, never imported: a
    section package imports nothing from the components inside it.

    Attributes:
        group: The section's identity, the ``group`` its components declare and the key the
            settings page styles it by (``"Grading"``). Never renamed (ADR-010: the page keys
            stored state by it).
        settings: The ids of its :class:`~omnia.core.components.sections.kinds.SectionSetting` s, in the
            order their tabs are drawn.
        facilities: The ids of its :class:`~omnia.core.components.sections.kinds.SectionFacility` s.
    """

    group: ClassVar[str] = ""
    settings: ClassVar[tuple[str, ...]] = ()
    facilities: ClassVar[tuple[str, ...]] = ()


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
