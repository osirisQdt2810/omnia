"""The named settings a scope keeps side by side, one of them in use (ADR-173).

A note type, or a card of it, is studied in more than one way: "say it on the front" one week,
"say it on the back" the next. Its scope in the override map (:mod:`.overrides`) may therefore keep
several full copies, each under a name of its own::

    {"name": "Vocabulary", "values": {...},          # what is read: the settings in use
     "in_use": "Say it on the front",
     "saved": [{"name": "Say it on the front", "values": {...}},
               {"name": "Say it on the back", "values": {...}}]}

``values`` stays the only thing a feature reads, so everything that reads or writes a scope works
as before: the settings in use are edited in ``values``, and are put back into their place in the
list when another is used. So the list's own copy of the one in use may be behind, and is never
read. A scope with no list has one unnamed copy, shown as :data:`FIRST_NAME`.

Names are the learner's: trimmed, never empty, unique within the scope whatever their case. The
scope's on/off switch belongs to the scope, not to one of its settings. Read leniently (an entry
without a name or a table of values is not shown), written by merging, like the map itself.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from omnia.core.components.config.note_types.copying import Scope
from omnia.core.components.config.note_types.overrides import NoteTypeOverrides

#: The key of a scope's list of named settings.
SAVED_KEY = "saved"
#: The key of the name of the one in use.
IN_USE_KEY = "in_use"
#: What the only settings of a scope are called until the learner names them (a stored name).
FIRST_NAME = "Settings 1"
#: The longest name kept.
MAX_NAME = 200


class NameTakenError(ValueError):
    """Another of the scope's settings has that name already."""


@dataclass(frozen=True)
class NamedSettings:
    """One of a scope's settings: its name, its values, and whether it is the one in use."""

    name: str
    values: Mapping[str, Any]
    in_use: bool


class NamedSettingsList:
    """The named settings of one stored scope. Each change answers the whole map to store.

    Args:
        overrides: The feature's stored override map.
        scope: The scope; it must be stored.

    Raises:
        ValueError: The scope has no settings of its own (nothing to name).
    """

    def __init__(self, overrides: NoteTypeOverrides, scope: Scope) -> None:
        if not overrides.has(scope.note_type_id, scope.card):
            raise ValueError("the scope has no settings of its own")
        self._overrides = overrides
        self._scope = scope

    @property
    def in_use(self) -> str:
        """The name of the settings in use."""
        name = self._stored().get(IN_USE_KEY)
        return name if isinstance(name, str) and name.strip() else FIRST_NAME

    def all(self) -> list[NamedSettings]:
        """Every one of the scope's settings, in the order they were made."""
        live = self._overrides.values_for(self._scope.note_type_id, self._scope.card)
        found: list[NamedSettings] = []
        for item in self._items():
            using = _same(item["name"], self.in_use)
            found.append(
                NamedSettings(item["name"], live if using else item["values"], using)
            )
        if not any(item.in_use for item in found):
            found.insert(0, NamedSettings(self.in_use, live, True))
        return found

    def add(self, name: str) -> dict[str, Any]:
        """The map with a copy of the settings in use under ``name``, now the one in use."""
        name = self._free(name)
        live = next(item for item in self.all() if item.in_use)
        return self._map([*self.all(), NamedSettings(name, live.values, False)], name)

    def use(self, name: str) -> dict[str, Any]:
        """The map with the settings called ``name`` in use (the ones before keep their name)."""
        return self._map(self.all(), self._find(name).name)

    def rename(self, name: str, to: str) -> dict[str, Any]:
        """The map with ``name`` called ``to``."""
        old = self._find(name)
        new = self._free(to, but=old.name)
        items = [
            NamedSettings(new, item.values, item.in_use) if item == old else item
            for item in self.all()
        ]
        return self._map(items, new if old.in_use else self.in_use)

    def remove(self, name: str) -> dict[str, Any]:
        """The map without the settings called ``name``.

        Raises:
            ValueError: They are the ones in use (use others first).
        """
        old = self._find(name)
        if old.in_use:
            raise ValueError("the settings in use are not removed")
        return self._map([item for item in self.all() if item != old], self.in_use)

    def _find(self, name: str) -> NamedSettings:
        for item in self.all():
            if _same(item.name, name):
                return item
        raise ValueError(f"no settings called {name!r}")

    def _free(self, name: str, *, but: str = "") -> str:
        """``name`` as it is kept, checked: not empty, not too long, no other's."""
        name = " ".join(name.split())
        if not name or len(name) > MAX_NAME:
            raise ValueError("a name has 1 to 200 characters")
        if any(_same(i.name, name) and not _same(i.name, but) for i in self.all()):
            raise NameTakenError(name)
        return name

    def _map(self, items: list[NamedSettings], in_use: str) -> dict[str, Any]:
        """The whole map with ``items`` as the scope's settings, ``in_use`` read."""
        result = self._overrides.raw()
        entry = result[self._scope.note_type_id]
        scope = entry["cards"][self._scope.card] if self._scope.card else entry
        scope[SAVED_KEY] = [
            {"name": item.name, "values": deepcopy(dict(item.values))} for item in items
        ]
        scope[IN_USE_KEY] = in_use
        chosen = next(item for item in items if _same(item.name, in_use))
        scope["values"] = deepcopy(dict(chosen.values))
        return result

    def _items(self) -> list[dict[str, Any]]:
        """The readable entries of the stored list, one a name."""
        stored = self._stored().get(SAVED_KEY)
        found: dict[str, dict[str, Any]] = {}
        for item in stored if isinstance(stored, list) else ():
            if not isinstance(item, Mapping):
                continue
            name, values = item.get("name"), item.get("values")
            if isinstance(name, str) and name.strip() and isinstance(values, Mapping):
                found.setdefault(
                    name.strip().casefold(),
                    {"name": name.strip(), "values": dict(values)},
                )
        return list(found.values())

    def _stored(self) -> Mapping[str, Any]:
        """The scope as stored."""
        entry = self._overrides.raw()[self._scope.note_type_id]
        scope = entry["cards"][self._scope.card] if self._scope.card else entry
        return scope if isinstance(scope, Mapping) else {}


def _same(left: str, right: str) -> bool:
    """Whether two names are one name, whatever their case."""
    return left.strip().casefold() == right.strip().casefold()
