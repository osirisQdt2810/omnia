"""Bringing the derived fields of existing notes up to date, for free.

A derived row (a picker, a filename extractor, a cloze) is a function of the note's other
fields. When the way it is worked out changes — a sample update ships a fixed tool — the notes
already in the collection keep the old values; this package works them out again, with no LLM,
and writes only what changed, as one undo step.

- ``rows``: :class:`DerivedRows`, which rows are free to re-run and which sound rows follow them.
- ``changes``: :class:`DerivedPass` and :class:`FieldChange`, one note's changed fields.
- ``writer``: :class:`DerivedWriter`, the changes written as one undo step.
- ``refresher``: :class:`DerivedFieldRefresher`, the background run published under
  :data:`DERIVED_REFRESH_SERVICE`.
- ``pending``: :class:`PendingRefreshes`, the refreshes a close cut short, run again at the next
  profile load.
"""

from omnia.plugins.intelligence.smart_notes.generation.derived.changes import (
    DerivedPass,
    FieldChange,
)
from omnia.plugins.intelligence.smart_notes.generation.derived.pending import (
    PendingRefreshes,
)
from omnia.plugins.intelligence.smart_notes.generation.derived.refresher import (
    DERIVED_REFRESH_SERVICE,
    DerivedFieldRefresher,
)
from omnia.plugins.intelligence.smart_notes.generation.derived.rows import DerivedRows
from omnia.plugins.intelligence.smart_notes.generation.derived.writer import (
    DerivedWriter,
)

__all__ = [
    "DERIVED_REFRESH_SERVICE",
    "DerivedFieldRefresher",
    "DerivedPass",
    "DerivedRows",
    "DerivedWriter",
    "FieldChange",
    "PendingRefreshes",
]
