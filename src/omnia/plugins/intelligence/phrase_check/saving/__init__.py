"""Phrase Check's saving: the card a correction becomes, and putting it into the collection.

* :mod:`.card` — the note type a saved correction becomes, and the card it renders as (pure);
* :mod:`.library` — the note type, the deck and the note; everything here touches ``col``, so
  the caller marshals it onto the Qt main thread.
"""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.saving.card import (
    FIELDS,
    NOTE_TYPE_NAME,
    note_fields,
)
from omnia.plugins.intelligence.phrase_check.saving.library import (
    DEFAULT_DECK,
    Saved,
    SaveError,
    save_correction,
)

__all__ = [
    "DEFAULT_DECK",
    "FIELDS",
    "NOTE_TYPE_NAME",
    "SaveError",
    "Saved",
    "note_fields",
    "save_correction",
]
