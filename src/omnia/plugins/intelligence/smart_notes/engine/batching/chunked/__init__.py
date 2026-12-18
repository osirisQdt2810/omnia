"""Chunks: one provider call for the same field across several notes (pure).

The batched way of running a wave, everything the package docstring of
:mod:`omnia.plugins.intelligence.smart_notes.engine.batching` describes:

- ``runner``: :class:`FieldBatchRunner`, a wave's eligible fields grouped into chunks.
- ``chunk_task``: :class:`ChunkTask`, one batched call and everything it degrades into.
- ``protocol``: the wire format — the envelope, the reply's items, and matching them back to
  notes by id (:func:`match_items`, :func:`collapsed_indexes`).
- ``budget``: :class:`FieldBudget`, how many items a field's chunk may hold, shared across
  workers.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.budget import (
    FieldBudget,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.chunk_task import (
    ChunkAttempt,
    ChunkTask,
    errored,
    produced,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.protocol import (
    ENVELOPE,
    ID_BYTES,
    ITEMS_SCHEMA,
    BatchShapeError,
    chunk_key,
    collapsed_indexes,
    match_items,
    parse_batch_items,
)
from omnia.plugins.intelligence.smart_notes.engine.batching.chunked.runner import (
    FieldBatchRunner,
)

__all__ = [
    "ENVELOPE",
    "ID_BYTES",
    "ITEMS_SCHEMA",
    "BatchShapeError",
    "ChunkAttempt",
    "ChunkTask",
    "FieldBatchRunner",
    "FieldBudget",
    "chunk_key",
    "collapsed_indexes",
    "errored",
    "match_items",
    "parse_batch_items",
    "produced",
]
