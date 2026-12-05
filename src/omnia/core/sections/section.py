"""One settings section's declaration (:class:`Section`)."""

from __future__ import annotations

from typing import ClassVar


class Section:
    """A section of the settings window, declared by the plugin package that holds it.

    Subclassed once per ``plugins/<section>/__init__.py`` and registered with
    :func:`~omnia.core.sections.registry.register_section`. Ids are named, never imported: a
    section package imports nothing from the components inside it.

    Attributes:
        group: The section's identity, the ``group`` its components declare and the key the
            settings page styles it by (``"Grading"``). Never renamed (ADR-010: the page keys
            stored state by it).
        settings: The ids of its :class:`~omnia.core.sections.setting.SectionSetting` s, in the
            order their tabs are drawn.
        facilities: The ids of its :class:`~omnia.core.sections.facility.SectionFacility` s.
    """

    group: ClassVar[str] = ""
    settings: ClassVar[tuple[str, ...]] = ()
    facilities: ClassVar[tuple[str, ...]] = ()
