"""Settings a note type, or a card of it, has of its own (ADR-090, ADR-098).

- ``copying``: :class:`ScopeCopy`, one scope's own settings copied onto another scope.
- ``completion``: :class:`OverrideCompletion`, which fills every stored scope with the settings
  it lacks, at what it reads today (the full-copy migration run at startup).
- ``overrides``: :class:`NoteTypeOverrides`, the ``note_type_overrides`` map of a feature's
  section (:data:`OVERRIDES_KEY`): full copies per note type and per card template, read
  leniently and written by merging.
- ``resolver``: :class:`NoteTypeSettings`, a feature's settings as they read on a note type or
  a card: its section, the note type's own values on top, the card's on top of those.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.components.config.note_types.completion import OverrideCompletion
from omnia.core.components.config.note_types.copying import Scope, ScopeCopy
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
    "OverrideCompletion",
    "OverrideEntry",
    "Scope",
    "ScopeCopy",
]
