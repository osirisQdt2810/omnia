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

A stored scope may be switched off (:data:`ENABLED_KEY`, beside its ``values``): its settings
are kept, but the feature does not run on its cards. A note type stores ``"enabled": false``
(on is the key's absence); a card stores a bool only where it differs from its note type's
switch. A card's own bool wins, else its note type's switch, else on. Only a literal bool on a
stored scope counts (a note type's ``true`` changes nothing); anything else reads as unset.

A section may also say whether the feature runs where nothing is stored
(:data:`RUN_UNLISTED_KEY`, beside the map; on when absent): off, a note type with no stored
scope is off, and so is every card of it without a scope of its own. A stored scope (a note type,
or a card under a note type that is not stored) follows its own switch as above.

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
#: The key of a scope's on/off switch, beside its ``values``.
ENABLED_KEY = "enabled"
#: The section's key: whether the feature runs on a note type it stores nothing for.
RUN_UNLISTED_KEY = "run_unlisted"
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
        enabled: The scope's own switch as stored, or None when it stores no bool.
    """

    note_type_id: str
    name: str
    values: Mapping[str, Any]
    card: str = ""
    enabled: bool | None = None


class NoteTypeOverrides:
    """The stored override map of one section: read leniently, written by merging.

    Args:
        stored: The map as stored. Anything but a table is no map at all.
        run_unlisted: Whether the feature runs on a note type the map stores nothing for.
    """

    def __init__(self, stored: Any, *, run_unlisted: bool = True) -> None:
        self._map: dict[str, Any] = dict(stored) if isinstance(stored, Mapping) else {}
        self._run_unlisted = run_unlisted

    @classmethod
    def of_section(cls, section: Mapping[str, Any]) -> NoteTypeOverrides:
        """The override map of a feature's raw section, with its :data:`RUN_UNLISTED_KEY`."""
        return cls(section.get(OVERRIDES_KEY), run_unlisted=cls.runs_unlisted(section))

    @staticmethod
    def runs_unlisted(section: Mapping[str, Any]) -> bool:
        """The section's :data:`RUN_UNLISTED_KEY`: only a literal ``false`` is off."""
        return section.get(RUN_UNLISTED_KEY) is not False

    @property
    def run_unlisted(self) -> bool:
        """Whether the feature runs on a note type the map stores nothing for."""
        return self._run_unlisted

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
                found.append(
                    OverrideEntry(str(key), label, values, enabled=self._switch(entry))
                )
            cards = self._cards(entry)
            for card in self.cards_of(key):
                found.append(
                    OverrideEntry(
                        str(key),
                        label,
                        self._values(str(key), card) or {},
                        card,
                        self._switch(cards.get(card)),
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

    def enabled(self, note_type_id: int | str, card: str = "") -> bool:
        """Whether the feature runs on the scope: the card's own bool, else its note type's
        switch (a stored ``false`` is off), else on. A scope not stored has no switch: a card
        without one follows its note type, and a note type without one reads
        :attr:`run_unlisted` (a stored card under it is listed, so it reads on).
        """
        key = str(note_type_id)
        if card and self.has(key, card):
            own = self._switch(self._cards(self._map.get(key)).get(card))
            return own if own is not None else self._inherited(key)
        if not self.has(key):
            return self._run_unlisted
        return self._inherited(key)

    def _inherited(self, key: str) -> bool:
        """What a stored card without a bool of its own reads: its note type's switch, on
        when the note type is not stored."""
        return not self.has(key) or self._switch(self._map.get(key)) is not False

    def with_enabled(
        self, note_type_id: int | str, on: bool, *, card: str = ""
    ) -> dict[str, Any]:
        """The whole map, with one stored scope switched ``on`` or off (a deep copy).

        A note type switched off stores ``"enabled": false``; switched on, the key goes. A card
        stores its bool only where it differs from its note type's switch; else the key goes.
        So a note type's switch also drops each of its cards' bools that now equals it.
        Everything else stored (other entries, the scope's values and other keys) is kept.

        Raises:
            ValueError: The scope is not stored (nothing to switch), or its note type's stored
                ``cards`` is not a table.
        """
        key = str(note_type_id)
        if not self.has(key, card):
            raise ValueError(
                f"note type {key}{'/' + card if card else ''}: not stored, so no switch"
            )
        result = self.raw()
        entry = result[key] = dict(result[key])
        if card:
            cards = entry[_CARDS] = dict(entry[_CARDS])
            scope = cards[card] = dict(cards[card])
            unset = on == self._inherited(key)
        else:
            scope = entry
            unset = on
        if unset:
            scope.pop(ENABLED_KEY, None)
        else:
            scope[ENABLED_KEY] = on
        if not card:
            self._drop_agreeing_cards(entry, on)
        return result

    @classmethod
    def _drop_agreeing_cards(cls, entry: dict[str, Any], on: bool) -> None:
        """Drop each card bool of ``entry`` (copied as it goes) that equals ``on``."""
        cards = entry.get(_CARDS)
        if not isinstance(cards, Mapping):
            return
        agreeing = [name for name, scope in cards.items() if cls._switch(scope) is on]
        if not agreeing:
            return
        cards = entry[_CARDS] = dict(cards)
        for name in agreeing:
            scope = cards[name] = dict(cards[name])
            scope.pop(ENABLED_KEY)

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
    def _switch(scope: Any) -> bool | None:
        """A scope's stored switch: a literal bool, else None (unset)."""
        if not isinstance(scope, Mapping):
            return None
        value = scope.get(ENABLED_KEY)
        return value if isinstance(value, bool) else None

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
