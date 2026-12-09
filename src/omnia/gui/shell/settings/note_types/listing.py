"""The note types a feature's Note types button lists: its rows, its badge, the ones to add.

Pure: no ``aqt``/``anki`` import (the collection's note types are handed in).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import NoteTypeOverrides, NoteTypeSettings

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository
    from omnia.core.plugin import Component


@dataclass(frozen=True)
class NoteTypeRow:
    """One note type with settings of its own, as the popover lists it.

    Attributes:
        id: The note type's id (a string, as stored).
        name: Its name in the collection, or the one stored when the collection lacks it.
        missing: Whether the collection lacks it (deleted, or another device's): its settings
            are kept, and it can only be removed.
        differs: How many of its settings are its own.
    """

    id: str
    name: str
    missing: bool
    differs: int


class NoteTypeListing:
    """The note types one feature gives settings of their own, against the collection's.

    Args:
        overrides: The feature's stored override map.
        collection: Every note type of the collection, as ``(id, name)``; empty when it cannot
            be read (the popover then lists the stored ones only).
    """

    def __init__(
        self, overrides: NoteTypeOverrides, collection: Sequence[tuple[int, str]]
    ) -> None:
        self._overrides = overrides
        self._names = {str(note_type_id): name for note_type_id, name in collection}

    def rows(self) -> list[NoteTypeRow]:
        """Each note type with settings of its own, by name (live names win, ids are stable)."""
        rows = [
            NoteTypeRow(
                id=entry.note_type_id,
                name=self._names.get(entry.note_type_id, entry.name)
                or entry.note_type_id,
                missing=entry.note_type_id not in self._names,
                differs=len(entry.values),
            )
            for entry in self._overrides.entries()
        ]
        return sorted(rows, key=lambda row: row.name.casefold())

    def addable(self) -> list[dict[str, str]]:
        """The collection's note types without settings of their own, by name."""
        found = [
            {"id": note_type_id, "name": name}
            for note_type_id, name in self._names.items()
            if not self._overrides.has(note_type_id)
        ]
        return sorted(found, key=lambda item: item["name"].casefold())

    def name_of(self, note_type_id: str) -> str:
        """The note type's name now: the collection's, else the stored one, else its id."""
        stored = next(
            (
                e.name
                for e in self._overrides.entries()
                if e.note_type_id == note_type_id
            ),
            "",
        )
        return self._names.get(note_type_id) or stored or note_type_id

    def payload(self) -> dict[str, Any]:
        """What the popover draws: its rows, the note types it can add, and the badge count."""
        rows = self.rows()
        return {
            "rows": [asdict(row) for row in rows],
            "addable": self.addable(),
            "count": len(rows),
        }

    @staticmethod
    def badge(plugin: Component, repo: ConfigRepository) -> tuple[Optional[int], bool]:
        """What ``plugin``'s header button says: ``(count, own page)``.

        ``count`` is how many note types have settings of their own, or None when the plugin
        offers none per note type (no button). A plugin that keeps a page of its own for them
        (``own_note_type_page``, Memory Stages) gets the button with no count, and that page
        wins over any flagged field.
        """
        if getattr(plugin, "own_note_type_page", False):
            return None, True
        model = getattr(plugin, "config_model", None)
        if model is None or not NoteTypeSettings.overridable_keys(model):
            return None, False
        overrides = NoteTypeOverrides.of_section(repo.raw_section(plugin.id))
        return len(overrides.entries()), False
