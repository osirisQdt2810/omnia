"""The collection a bundle is exported from or imported into (:class:`TransferTarget`)."""

from __future__ import annotations

from typing import Any

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.records.store import (
    SmartNotesStore,
)

#: The collection-config key the Smart Notes settings live under (ADR-006). Taken FROM the
#: store rather than restated: two spellings of one key is a rename waiting to go wrong.
SMART_NOTES_KEY = SmartNotesStore.KEY


class TransferError(RuntimeError):
    """An export or import could not proceed (message is safe to show the user)."""


class TransferTarget:
    """One open collection's Smart Notes settings, read and written for a transfer.

    Taken as an argument rather than reached for through ``mw``, so the same code runs under the
    GUI, under a script against a closed collection, and under a test with a fake.
    """

    def __init__(self, col: Any) -> None:
        self._col = col

    @property
    def col(self) -> Any:
        """The collection itself."""
        return self._col

    # --- reading the collection ---------------------------------------------------------------
    def store(self) -> SmartNotesStore:
        """The settings store, bound to THIS collection.

        Reusing it rather than reading ``col.get_config`` here is what keeps one owner of the key
        and one definition of the blob's shape — and means an import goes through the model that
        validates it instead of writing a raw dict past it.
        """
        return SmartNotesStore(col_provider=lambda: self._col)

    def settings(self) -> SmartNotesSettings:
        """The collection's whole Smart Notes settings, through the store that validates them."""
        return self.store().load()

    def deck_ids(self, deck_names: list[str]) -> list[int]:
        """The ids of the decks this collection has among ``deck_names``."""
        ids: list[int] = []
        for name in deck_names:
            deck = self._col.decks.by_name(name)
            if deck is not None:
                ids.append(int(deck["id"]))
        return ids

    def write_config_entry(self, config: SmartNotesNoteTypeConfig) -> None:
        """Replace (or append) this note type's entry, leaving every other one untouched.

        Loading, editing and saving the WHOLE settings object is what keeps the other note types'
        setups and the global flags intact — the config key holds all of them together, and
        ``PersistedModel``'s ``extra="allow"`` carries through anything a newer Omnia added.
        """
        settings = self.settings()
        entries = list(settings.note_types)
        for index, entry in enumerate(entries):
            if entry.note_type == config.note_type:
                entries[index] = config
                break
        else:
            entries.append(config)
        self.store().save(settings.copy(update={"note_types": entries}))
