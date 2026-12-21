"""Moving a retired per-scope on/off setting into the scopes' own switch, once.

Before a scope could be switched off (:data:`~.overrides.ENABLED_KEY`), a feature that wanted
"not on this note type" offered a bool setting per scope (Voice Answer's ``answer_by_voice``).
A feature that retires one names it in ``Component.former_scope_switch``, and the manager runs
:class:`ScopeSwitchAdoption` over its section at startup:

- a note type whose values hold the key ``false`` is switched off (``"enabled": false``);
- a card whose values hold a bool that differs from its note type's switch (as it reads after
  the note type step) stores that bool; one that agrees stores nothing;
- a scope that already stores a bool switch keeps it;
- then the key leaves every scope's values. A value that is not a bool is left as stored.

Idempotent: once no scope holds a bool under the key, nothing is written. A feature-wide value
of the key (in the section itself) is not this class's business: the manager says it in the log.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.components.config.note_types.overrides import (
    ENABLED_KEY,
    NoteTypeOverrides,
)


class ScopeSwitchAdoption:
    """Turns one retired per-scope bool setting into the scopes' own switches.

    Args:
        key: The retired setting's key inside a scope's ``values``.
    """

    def __init__(self, key: str) -> None:
        self._key = key

    def adopt(self, section: Mapping[str, Any]) -> Optional[dict[str, Any]]:
        """The section's override map with the key moved into switches, or None when no
        scope holds it as a bool (nothing to write).
        """
        overrides = NoteTypeOverrides.of_section(section)
        before = overrides.raw()
        table = overrides.raw()
        entries = overrides.entries()
        for entry in entries:
            if (
                not entry.card
                and entry.enabled is None
                and entry.values.get(self._key) is False
            ):
                self._scope(table, entry.note_type_id, "")[ENABLED_KEY] = False
        switched = NoteTypeOverrides(table)
        for entry in entries:
            value = entry.values.get(self._key)
            if (
                entry.card
                and entry.enabled is None
                and isinstance(value, bool)
                and value != switched.enabled(entry.note_type_id)
            ):
                self._scope(table, entry.note_type_id, entry.card)[ENABLED_KEY] = value
        for entry in entries:
            if isinstance(entry.values.get(self._key), bool):
                scope = self._scope(table, entry.note_type_id, entry.card)
                values = dict(scope["values"])
                values.pop(self._key)
                scope["values"] = values
        return None if table == before else table

    @staticmethod
    def _scope(table: dict[str, Any], note_type_id: str, card: str) -> dict[str, Any]:
        """The mutable dict of a readable scope (made a plain dict along the way)."""
        entry = table[note_type_id] = dict(table[note_type_id])
        if not card:
            return entry
        cards = entry["cards"] = dict(entry["cards"])
        scope: dict[str, Any] = dict(cards[card])
        cards[card] = scope
        return scope
