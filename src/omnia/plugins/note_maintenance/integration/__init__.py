"""Note Maintenance's Anki glue: the one writer.

* :mod:`.apply` — :class:`ChangeApplier`, which writes a confirmed plan inside a
  ``CollectionOp``, as one undo step. Nothing else in the plugin touches the collection.
"""

from __future__ import annotations

from omnia.plugins.note_maintenance.integration.apply import (
    ApplyOutcome,
    ChangeApplier,
)

__all__ = ["ApplyOutcome", "ChangeApplier"]
