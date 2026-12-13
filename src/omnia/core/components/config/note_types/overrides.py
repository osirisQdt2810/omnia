"""The note types, and the cards of them, a feature's section gives settings of their own.

A feature's section in ``features.toml`` may hold one more key, :data:`OVERRIDES_KEY`: a map of
note type id (as a string) to an entry (ADR-090, ADR-098)::

    {"<ntid>": {"name": "Vocabulary", "values": {...},
                "cards": {"word2mean": {"values": {...}}}}}

A stored ``values`` is a **full copy**: every setting the feature offers per note type, at what
it read when it was saved, so a later change to the feature's own setting never reaches it. A
card template may have a copy of its own under its note type, keyed by the template's **name**
(ADR-095's precedent): ``cards`` holds one ``{"values": …}`` per card. An entry with ``cards``
but no ``values`` table means only those cards have settings of their own, not the note type.
``name`` is for display (a renamed note type keeps its id). The map is synced with the
section, and an older build keeps it as an unknown key (ADR-010).

Read leniently: a map, an entry, a ``values``, a ``cards`` or a card that is not a table counts
as absent, and nothing is rewritten on load. Written by merging: every other entry, every other
card, and every key of an entry or value this build does not know, is kept as stored
(CONVENTIONS, "Config schema").

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

#: The key of the override map inside a feature's section.
OVERRIDES_KEY = "note_type_overrides"
#: The key of an entry's card scopes.
_CARDS = "cards"
#: The key of a scope's values.
_VALUES = "values"


@dataclass(frozen=True)
class OverrideEntry:
    """One stored scope's own settings: a note type's, or one of its cards'.

    Attributes:
        note_type_id: The note type's id, as the map's key (a string).
        name: The note type's name when it was saved: shown for one the collection lacks.
        values: The settings the scope has of its own (a full copy since ADR-098).
        card: ``""`` for the note type itself, else the card template's name.
    """

    note_type_id: str
    name: str
    values: Mapping[str, Any]
    card: str = ""


class NoteTypeOverrides:
    """The stored override map of one section: read leniently, written by merging.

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
        """Every stored scope: a note type's own (when stored), then its cards, in stored order.

        A malformed scope is left out, not dropped.
        """
        found = []
        for key in self._map:
            entry = self._map[key]
            if not isinstance(entry, Mapping):
                continue
            name = entry.get("name")
            label = name if isinstance(name, str) else ""
            values = self._values(str(key))
            if values is not None:
                found.append(OverrideEntry(str(key), label, values))
            for card in self.cards_of(key):
                found.append(
                    OverrideEntry(
                        str(key), label, self._values(str(key), card) or {}, card
                    )
                )
        return found

    def values_for(self, note_type_id: int | str, card: str = "") -> dict[str, Any]:
        """The scope's own settings; ``{}`` when it has none or it is unreadable."""
        values = self._values(str(note_type_id), card)
        return dict(values) if values is not None else {}

    def has(self, note_type_id: int | str, card: str = "") -> bool:
        """Whether the scope is stored: its ``values`` is a table (an empty one counts)."""
        return self._values(str(note_type_id), card) is not None

    def cards_of(self, note_type_id: int | str) -> list[str]:
        """The card templates of the note type with a readable scope, in stored order."""
        cards = self._cards(self._map.get(str(note_type_id)))
        key = str(note_type_id)
        return [str(c) for c in cards if self._values(key, str(c)) is not None]

    def with_entry(
        self,
        note_type_id: int | str,
        name: str,
        values: Mapping[str, Any],
        *,
        known: frozenset[str],
        card: str = "",
    ) -> dict[str, Any]:
        """The whole map, with one scope holding ``values``.

        Merged onto what is stored: the other entries, the other level of this entry (its
        cards for a note type, the note type and the other cards for a card), every key of the
        entry or the card besides ``values``, and the stored values of keys this build does not
        offer (``known``: the keys it does) are all kept. A known key absent from ``values`` is
        dropped.

        Args:
            note_type_id: The note type's id.
            name: Its name now, kept for display.
            values: The scope's own settings, the known ones only.
            known: The keys this build offers per note type.
            card: ``""`` for the note type itself, else the card template's name.

        Returns:
            A deep copy of the map to store under :data:`OVERRIDES_KEY`.

        Raises:
            ValueError: A card save onto an entry whose stored ``cards`` is not a table: it
                is kept as stored, so the save is refused rather than replacing it.
        """
        key = str(note_type_id)
        result = self.raw()
        old = result.get(key)
        entry = dict(old) if isinstance(old, Mapping) else {}
        entry["name"] = name
        if not card:
            entry[_VALUES] = self._merged(entry.get(_VALUES), values, known)
        else:
            cards = entry.get(_CARDS, {})
            if not isinstance(cards, Mapping):
                raise ValueError(
                    f"note type {key}: its stored {_CARDS!r} is not a table"
                )
            cards = dict(cards)
            old_card = cards.get(card)
            scope = dict(old_card) if isinstance(old_card, Mapping) else {}
            scope[_VALUES] = self._merged(scope.get(_VALUES), values, known)
            cards[card] = scope
            entry[_CARDS] = cards
        result[key] = entry
        return result

    def without(self, note_type_id: int | str, card: str = "") -> dict[str, Any]:
        """The whole map without one scope (a deep copy).

        ``card`` ``""`` drops the whole entry, its cards included. A card drops only that card,
        and the entry too when nothing of it is left but its name.
        """
        key = str(note_type_id)
        result = self.raw()
        if not card:
            result.pop(key, None)
            return result
        entry = result.get(key)
        if not isinstance(entry, dict):
            return result
        cards = entry.get(_CARDS)
        if isinstance(cards, dict):
            cards.pop(card, None)
            if not cards:
                entry.pop(_CARDS)
        if not set(entry) - {"name"}:
            result.pop(key)
        return result

    def raw(self) -> dict[str, Any]:
        """The map as stored, every entry included (a deep copy)."""
        return deepcopy(self._map)

    @staticmethod
    def _merged(
        stored: Any, values: Mapping[str, Any], known: frozenset[str]
    ) -> dict[str, Any]:
        """``values`` over the stored values this build does not know (those are kept)."""
        kept = (
            {k: v for k, v in stored.items() if k not in known}
            if isinstance(stored, Mapping)
            else {}
        )
        return {**kept, **deepcopy(dict(values))}

    @staticmethod
    def _cards(entry: Any) -> Mapping[str, Any]:
        """An entry's card scopes, ``{}`` when the entry or its ``cards`` are not tables."""
        if not isinstance(entry, Mapping):
            return {}
        cards = entry.get(_CARDS)
        return cards if isinstance(cards, Mapping) else {}

    def _values(self, key: str, card: str = "") -> Mapping[str, Any] | None:
        """A scope's values, or None when the scope is absent or not a table."""
        entry = self._map.get(key)
        if not isinstance(entry, Mapping):
            return None
        scope = self._cards(entry).get(card) if card else entry
        if not isinstance(scope, Mapping):
            return None
        values = scope.get(_VALUES)
        return values if isinstance(values, Mapping) else None
