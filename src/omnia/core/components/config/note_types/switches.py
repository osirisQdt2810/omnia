"""Moving a retired per-scope on/off setting into the scopes' own switch, once.

Before a scope could be switched off (:data:`~.overrides.ENABLED_KEY`), a feature that wanted
"not on this note type" offered a bool setting per scope of its own. A feature that retires one names it in ``Component.former_scope_switch``, and the manager runs
:class:`ScopeSwitchAdoption` over its section at startup:

- a note type whose values hold the key ``false`` is switched off (``"enabled": false``);
- a card whose values hold a bool that differs from its note type's switch (as it reads after
  the note type step) stores that bool; one that agrees stores nothing;
- a scope that already stores a bool switch keeps it, and so does every card of a note type
  that stored one before this pass: the switches were set by this build, so a key found beside
  them was filled back in by an older build (its completion copies the feature's value into
  every scope) and says nothing the learner chose;
- then the key leaves every scope's values. A value that is not a bool is left as stored.

Idempotent: once no scope holds a bool under the key, nothing is written.

The key's feature-wide value (in the section itself) said what a note type with no scope read.
``false`` there (on only where a scope said so) becomes the section's ``run_unlisted = false``
(:meth:`ScopeSwitchAdoption.feature_wide`), unless the section already stores one, and the key
leaves the section; ``true`` or anything else is left as stored (it changes nothing).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.components.config.note_types.overrides import (
    ENABLED_KEY,
    RUN_UNLISTED_KEY,
    NoteTypeOverrides,
)


class ScopeSwitchAdoption:
    """Turns one retired per-scope bool setting into the scopes' own switches.

    Args:
        key: The retired setting's key inside a scope's ``values``.
    """

    def __init__(self, key: str) -> None:
        self._key = key

    def feature_wide(self, section: Mapping[str, Any]) -> Optional[dict[str, Any]]:
        """What the section's own ``false`` under the key becomes: ``{run_unlisted: False}``,
        or ``{}`` when the section already stores a ``run_unlisted`` (it wins, whatever it
        holds: one that is not a bool reads as on, and stays as stored). None when the section
        holds no ``false`` under the key (nothing to write, nothing to drop); otherwise the
        caller writes the result and drops the key from the section.
        """
        if section.get(self._key) is not False:
            return None
        if RUN_UNLISTED_KEY in section:
            return {}
        return {RUN_UNLISTED_KEY: False}

    def adopt(self, section: Mapping[str, Any]) -> Optional[dict[str, Any]]:
        """The section's override map with the key moved into switches, or None when no
        scope holds it as a bool (nothing to write).
        """
        overrides = NoteTypeOverrides.of_section(section)
        before = overrides.raw()
        table = overrides.raw()
        entries = overrides.entries()
        # Note types whose switch this build stored: their cards' key is an older build's fill.
        switched_before = {
            e.note_type_id for e in entries if not e.card and e.enabled is not None
        }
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
                and entry.note_type_id not in switched_before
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
