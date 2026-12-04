"""Smart Notes generating in Anki: batches, review time, a field edited in review, on request.

* :mod:`.batch` — :class:`BatchGenerator`, the cancellable, counted batch over many notes;
* :mod:`.progress` — where a batch reports how far it has got (a modal, a bar, or nothing);
* :mod:`.review` — :class:`ReviewTimeEvaluator`, pre-generation for the card on screen;
* :mod:`.review_edit` — :class:`ReviewEditRefresher`, the derived fields refreshed after an edit
  while reviewing;
* :mod:`.regen` — :class:`RegenerationService`, the capability published for other plugins.
"""

from __future__ import annotations

from omnia.plugins.smart_notes.integration.generation.batch import (
    BatchGenerator,
    BatchSummary,
    flush_pending_writes,
    materialize,
    note_materializer,
)
from omnia.plugins.smart_notes.integration.generation.progress import (
    BackgroundBar,
    ModalDialog,
    ProgressSurface,
    Silent,
    surface_for,
)
from omnia.plugins.smart_notes.integration.generation.regen import (
    REGENERATION_SERVICE,
    FieldOutcome,
    RegenerationService,
)
from omnia.plugins.smart_notes.integration.generation.review import (
    ReviewTimeEvaluator,
)
from omnia.plugins.smart_notes.integration.generation.review_edit import (
    ReviewEditRefresher,
)

__all__ = [
    "REGENERATION_SERVICE",
    "BackgroundBar",
    "BatchGenerator",
    "BatchSummary",
    "FieldOutcome",
    "ModalDialog",
    "ProgressSurface",
    "RegenerationService",
    "ReviewEditRefresher",
    "ReviewTimeEvaluator",
    "Silent",
    "flush_pending_writes",
    "materialize",
    "note_materializer",
    "surface_for",
]
