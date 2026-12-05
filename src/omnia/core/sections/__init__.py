"""Settings sections, and the two kinds of component that belong to a section (ADR-063).

The settings window groups everything into sections — Reviewing, Grading, AI, Editing,
Samples & study, Progress and General. A plugin package under ``plugins/<section>/`` declares
its section here, and core holds only the mechanism: it never learns which sections exist.

- ``section``: :class:`Section`, one section's declaration: its group, its settings in tab
  order and its facilities.
- ``registry``: :func:`register_section` and :func:`registered_sections`.
- ``setting``: :class:`SectionSetting`, a component that is a setting of its section (always
  on, drawn as a tab of the section's settings window).
- ``facility``: :class:`SectionFacility`, a component that is a section's library or service
  (always on, with no switch and no tab).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.sections.facility import SectionFacility
from omnia.core.sections.registry import (
    SECTION_REGISTRY,
    register_section,
    registered_sections,
)
from omnia.core.sections.section import Section
from omnia.core.sections.setting import SectionSetting

__all__ = [
    "SECTION_REGISTRY",
    "Section",
    "SectionFacility",
    "SectionSetting",
    "register_section",
    "registered_sections",
]
