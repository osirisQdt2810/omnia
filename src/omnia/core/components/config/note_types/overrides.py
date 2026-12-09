"""The note types a feature's section gives settings of their own (ADR-089).

A feature's section in ``features.toml`` may hold one more key, :data:`OVERRIDES_KEY`: a map of
note type id (as a string) to ``{"name": …, "values": {…}}``. ``values`` holds only the settings
that differed from the feature's own when they were saved; ``name`` is for display (a renamed
note type keeps its id). The map is synced with the section, and an older build keeps it as an
unknown key (ADR-010).

Read leniently: a map, an entry or a ``values`` that is not a table counts as no entry, and
nothing is rewritten on load. Written by merging: every other entry, and every key of an entry
this build does not know, is kept as stored (CONVENTIONS, "Config schema").

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

#: The key of the override map inside a feature's section.
OVERRIDES_KEY = "note_type_overrides"


@dataclass(frozen=True)
class OverrideEntry:
    """One note type's own settings, as stored.

    Attributes:
        note_type_id: The note type's id, as the map's key (a string).
        name: Its name when it was saved: shown for a note type the collection lacks.
        values: The settings it has of its own (only those that differed when saved).
    """

    note_type_id: str
    name: str
    values: Mapping[str, Any]


class NoteTypeOverrides:
    """The stored ``{id: {name, values}}`` map of one section: read leniently, written by merging.

    Args:
        stored: The map as stored. Anything but a table is no map at all.
    """

    def __init__(self, stored: Any) -> None:
        self._map: dict[str, Any] = dict(stored) if isinstance(stored, Mapping) else {}

    @classmethod
    def of_section(cls, section: Mapping[str, Any]) -> NoteTypeOverrides:
        """The override map of a feature's raw section."""
        return cls(section.get(OVERRIDES_KEY))

    def entries(self) -> list[OverrideEntry]:
        """Every readable entry, in stored order (a malformed one is left out, not dropped)."""
        found = []
        for key in self._map:
            values = self._values(key)
            if values is not None:
                entry = self._map[key]
                name = entry.get("name")
                found.append(
                    OverrideEntry(
                        str(key), name if isinstance(name, str) else "", values
                    )
                )
        return found

    def values_for(self, note_type_id: int | str) -> dict[str, Any]:
        """The note type's own settings; ``{}`` when it has none or its entry is unreadable."""
        values = self._values(str(note_type_id))
        return dict(values) if values is not None else {}

    def has(self, note_type_id: int | str) -> bool:
        """Whether the note type has a readable entry (one with no values counts)."""
        return self._values(str(note_type_id)) is not None

    def with_entry(
        self,
        note_type_id: int | str,
        name: str,
        values: Mapping[str, Any],
        *,
        known: frozenset[str],
    ) -> dict[str, Any]:
        """The whole map, with the note type's entry holding ``values``.

        Merged onto what is stored: the other entries, the entry's own keys besides ``name``
        and ``values``, and the stored values of keys this build does not offer (``known``:
        the keys it does) are all kept. A known key absent from ``values`` is dropped — it
        reads the feature's own setting again.

        Args:
            note_type_id: The note type's id.
            name: Its name now, kept for display.
            values: Its own settings, the known ones only.
            known: The keys this build offers per note type.

        Returns:
            A deep copy of the map to store under :data:`OVERRIDES_KEY`.
        """
        key = str(note_type_id)
        result = self.raw()
        old = result.get(key)
        entry = dict(old) if isinstance(old, Mapping) else {}
        stored = entry.get("values")
        kept = (
            {k: v for k, v in stored.items() if k not in known}
            if isinstance(stored, Mapping)
            else {}
        )
        entry["name"] = name
        entry["values"] = {**kept, **deepcopy(dict(values))}
        result[key] = entry
        return result

    def without(self, note_type_id: int | str) -> dict[str, Any]:
        """The whole map without the note type's entry (a deep copy)."""
        result = self.raw()
        result.pop(str(note_type_id), None)
        return result

    def raw(self) -> dict[str, Any]:
        """The map as stored, every entry included (a deep copy)."""
        return deepcopy(self._map)

    def _values(self, key: str) -> Mapping[str, Any] | None:
        """An entry's values, or None when the entry or its values are not tables."""
        entry = self._map.get(key)
        if not isinstance(entry, Mapping):
            return None
        values = entry.get("values", {})
        return values if isinstance(values, Mapping) else None
