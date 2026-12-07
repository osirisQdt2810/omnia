"""Cultivation's daily run, its read of the collection, and the state it keeps.

Headless-testable: the collection is passed in.

* :mod:`.service` — :class:`CultivationService`, the English status card, counted from the start
  day on;
* :mod:`.reader` — :class:`CollectionReader`, which turns the collection (passed in, so it runs
  in a ``QueryOp`` and against a fake in tests) into an :class:`AnkiSnapshot`, strictly
  read-only;
* :mod:`.store` — :class:`CultivationStore`, the plugin's own SQLite file in
  ``user_files/cultivation/``.
"""

from __future__ import annotations

from omnia.plugins.progress.cultivation.tracking.reader import (
    AnkiSnapshot,
    CollectionReader,
    Health,
)
from omnia.plugins.progress.cultivation.tracking.service import CultivationService
from omnia.plugins.progress.cultivation.tracking.store import (
    ANKI,
    CultivationStore,
    DailyRow,
)

__all__ = [
    "ANKI",
    "AnkiSnapshot",
    "CollectionReader",
    "CultivationService",
    "CultivationStore",
    "DailyRow",
    "Health",
]
