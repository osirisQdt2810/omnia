"""Cancellable, counted batch generation for smart_notes (Browser + sidebar batches).

Ports the reference add-on's ``process_cards_with_progress``: generate smart fields for many
notes off the Qt main thread behind a cancellable progress dialog ("Generating (n/total)").
Per-note semantics — the dependency order, the block gate, the skip predicate, the chaining —
belong to :class:`~omnia.plugins.intelligence.smart_notes.engine.note_run.NoteRun`; this package
drives several of those at once so the provider is not left idle between one note's round trips.

- ``generator``: :class:`BatchGenerator`, a run's shape — cohort → round → wave — on one
  background driver thread.
- ``item``: one note's plan, its run while live, and its outcome.
- ``write_back``: :class:`BatchWriteBack`, the outcomes written back on the main thread in
  slices, and :func:`flush_pending_writes` for profile close.
- ``summary``: :class:`BatchSummary`, what the run did, as one line a learner reads.
- ``materializer``: a generated result turned into what a field stores, media written once.

Callers import from this package. A test that patches something the package uses internally
patches the defining submodule.
"""

from omnia.plugins.intelligence.smart_notes.generation.batch.generator import (
    BatchGenerator,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.materializer import (
    materialize,
    note_materializer,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.summary import BatchSummary
from omnia.plugins.intelligence.smart_notes.generation.batch.write_back import (
    BatchWriteBack,
    flush_pending_writes,
)

__all__ = [
    "BatchGenerator",
    "BatchSummary",
    "BatchWriteBack",
    "flush_pending_writes",
    "materialize",
    "note_materializer",
]
