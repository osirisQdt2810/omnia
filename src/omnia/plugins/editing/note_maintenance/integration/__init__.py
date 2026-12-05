"""Note Maintenance's Anki glue: reading the selected notes, and the one writer.

* :mod:`.apply` — :class:`ChangeApplier`, which writes a confirmed plan inside a
  ``CollectionOp``, as one undo step. Nothing else in the plugin writes to the collection;
* :mod:`.note_reader` — the selected notes, read as the :class:`NoteView` snapshots the tasks
  work on.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.integration.apply import (
    ApplyOutcome,
    ChangeApplier,
)
from omnia.plugins.editing.note_maintenance.integration.note_reader import note_views

__all__ = ["ApplyOutcome", "ChangeApplier", "note_views"]
