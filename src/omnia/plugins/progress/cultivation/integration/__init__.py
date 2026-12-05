"""Cultivation's read of the Anki collection — strictly read-only.

* :mod:`.reader` — :class:`CollectionReader`, which turns the collection (passed in, so it runs
  in a ``QueryOp`` and against a fake in tests) into an :class:`AnkiSnapshot`.
"""

from __future__ import annotations

from omnia.plugins.progress.cultivation.integration.reader import (
    AnkiSnapshot,
    CollectionReader,
    Health,
)

__all__ = ["AnkiSnapshot", "CollectionReader", "Health"]
