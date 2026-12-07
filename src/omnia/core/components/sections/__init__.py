"""Settings sections, and the two kinds of component that belong to a section (ADR-063).

The settings window groups everything into sections — Reviewing, Grading, AI, Editing,
Samples & study, Progress and General. A plugin package under ``plugins/<section>/`` declares
its section here, and core holds only the mechanism: it never learns which sections exist.

- ``declaration``: :class:`Section`, one section's declaration: its group, its settings in
  tab order and its facilities; and :func:`register_section` / :func:`registered_sections`.
- ``kinds``: :class:`SectionSetting`, a component that is a setting of its section (always
  on, drawn as a tab of the section's settings window), and :class:`SectionFacility`, a
  component that is a section's library or service (always on, with no switch and no tab).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.components.sections.declaration import (
    SECTION_REGISTRY,
    Section,
    register_section,
    registered_sections,
)
from omnia.core.components.sections.kinds import SectionFacility, SectionSetting

__all__ = [
    "SECTION_REGISTRY",
    "Section",
    "SectionFacility",
    "SectionSetting",
    "register_section",
    "registered_sections",
]
