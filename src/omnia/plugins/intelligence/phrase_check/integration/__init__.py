"""Phrase Check's Anki glue: putting a saved correction into the collection.

* :mod:`.library` — the note type, the deck and the note; everything here touches ``col``, so
  the caller marshals it onto the Qt main thread.
"""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.integration.library import (
    DEFAULT_DECK,
    Saved,
    SaveError,
    save_correction,
)

__all__ = ["DEFAULT_DECK", "SaveError", "Saved", "save_correction"]
