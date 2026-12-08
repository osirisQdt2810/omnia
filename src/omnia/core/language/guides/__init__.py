"""Omnia's user guides, read: the pages that ship, their links, and their sections (pure).

Read by the guide reader in a pane (``gui/shell/guides``) and indexed by the Assistant
(``core/intelligence/assistant``), so it lives in ``core``, which the Assistant may import and ``gui`` may
not be imported by:

* :mod:`.catalog` — :class:`GuideCatalog`, every guide page under the guidance root with its
  translations, and where a link on one goes; :class:`TitledGuide`, a page with its name;
* :mod:`.sections` — :class:`GuideSections`, a page cut into its ``##`` sections, identically for
  every reader;
* :mod:`.defaults` — :class:`GuideDefaults`, the learner's own value written after each default a
  page quotes that they changed (the reader's only; the Assistant indexes the defaults).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.language.guides.catalog import (
    EXTERNAL_SCHEMES,
    IMAGE_TYPES,
    GuideCatalog,
    GuideDocument,
    GuideLink,
    TitledGuide,
)
from omnia.core.language.guides.defaults import (
    GuideDefaults,
    SettingMarker,
    SettingValues,
)
from omnia.core.language.guides.sections import GuideSection, GuideSections

__all__ = [
    "EXTERNAL_SCHEMES",
    "IMAGE_TYPES",
    "GuideCatalog",
    "GuideDefaults",
    "GuideDocument",
    "GuideLink",
    "GuideSection",
    "GuideSections",
    "SettingMarker",
    "SettingValues",
    "TitledGuide",
]
