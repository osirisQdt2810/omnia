"""Settings a note type has of its own (ADR-089): the stored map, and the settings per card.

- ``overrides``: :class:`NoteTypeOverrides`, the ``note_type_overrides`` map of a feature's
  section (:data:`OVERRIDES_KEY`), read leniently and written by merging.
- ``resolver``: :class:`NoteTypeSettings`, a feature's settings as they read on a note type or
  a card: its section with that note type's own values on top.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.components.config.note_types.overrides import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
    OverrideEntry,
)
from omnia.core.components.config.note_types.resolver import NoteTypeSettings

__all__ = [
    "OVERRIDES_KEY",
    "NoteTypeOverrides",
    "NoteTypeSettings",
    "OverrideEntry",
]
