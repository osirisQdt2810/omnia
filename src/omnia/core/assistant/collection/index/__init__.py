"""The learner's card templates and notes, as passages the Assistant finds by relevance (ADR-069).

* :mod:`.passages` — :class:`CollectionPassages`, a template side or a note as a passage;
* :mod:`.collection_index` — :class:`CollectionIndex`, those passages indexed and refreshed
  before each question, reading only what changed.

Pure: no ``aqt``/``anki`` at import.
"""

from __future__ import annotations

from omnia.core.assistant.collection.index.collection_index import (
    CollectionIndex,
    CollectionReads,
)
from omnia.core.assistant.collection.index.passages import CollectionPassages

__all__ = ["CollectionIndex", "CollectionPassages", "CollectionReads"]
