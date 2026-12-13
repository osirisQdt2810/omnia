"""Freezing each stored scope at what it reads today: the full-copy migration (ADR-098).

Before ADR-098 a note type's stored ``values`` held only the settings that differed when it was
saved, so a key left out followed every later edit of the feature's own setting. Since then a
stored scope is a full copy. :class:`OverrideCompletion` fills each stored scope (a note type's,
or a card's under it) with every setting it lacks, at the value it reads now — the resolver's own
parse, validators included — so nothing a learner sees changes, and later default edits no
longer reach it.

Idempotent: once every scope is full it returns None and nothing is written. It only adds
missing keys, and changes a stored value only where adding them alone would change what the
scope reads: a value an older build wrote (Answer Grading's legacy grades, which the model
translates together with their neighbours) can read differently once the neighbours are its
own. Such a scope is written whole, every known key at what it reads; a scope that would still
read differently is left as it is. Unknown entries, entry keys and values are kept (ADR-010); a
malformed scope is left exactly as it is.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from pydantic import BaseModel

from omnia.core.components.config.note_types.overrides import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
    OverrideEntry,
)
from omnia.core.components.config.note_types.resolver import NoteTypeSettings


class OverrideCompletion:
    """Fills every stored scope of one feature's section with the flagged keys it lacks.

    Args:
        model: The feature's settings model (its ``per_note_type`` fields are the keys).
        plugin_id: Named in the resolver's log line of a scope that does not parse.
    """

    def __init__(self, model: type[BaseModel], plugin_id: str = "") -> None:
        self._model = model
        self._plugin_id = plugin_id
        self._known = NoteTypeSettings.overridable_keys(model)

    def complete(self, section: Mapping[str, Any]) -> Optional[dict[str, Any]]:
        """The section's override map with every scope full, or None when nothing is missing.

        None too when the model flags nothing (Grading Status keeps its order in the same map)
        or no scope is stored. Each scope's missing keys take the value it reads today: a card
        scope layered over its note type's, a note type's over the section; a scope that no
        longer parses reads the feature's own settings, so it is frozen at those.
        """
        if not self._known:
            return None
        overrides = NoteTypeOverrides.of_section(section)
        pending = [
            entry
            for entry in overrides.entries()
            if not self._known <= entry.values.keys()
        ]
        if not pending:
            return None
        resolver = NoteTypeSettings(self._model, section, plugin_id=self._plugin_id)
        reads = {
            (e.note_type_id, e.card): resolver.for_note_type(e.note_type_id, e.card)
            for e in pending
        }
        result = overrides.raw()
        for entry in pending:
            missing = self._known - entry.values.keys()
            self._write(result, entry, reads, {**entry.values}, missing)
        for entry in self._changed(section, result, pending, reads):
            self._write(result, entry, reads, {**entry.values}, self._known)
        for entry in self._changed(section, result, pending, reads):
            self._write(result, entry, reads, {**entry.values}, frozenset())
        return None if result == overrides.raw() else result

    def _write(
        self,
        table: dict[str, Any],
        entry: OverrideEntry,
        reads: Mapping[tuple[str, str], BaseModel],
        stored: dict[str, Any],
        keys: frozenset[str] | set[str],
    ) -> None:
        """Set the scope's values: ``stored`` with ``keys`` at what the scope reads today."""
        read = reads[(entry.note_type_id, entry.card)]
        # The attribute, not ``.dict()``: a model may leave never-set keys out of its
        # serialized form (Answer Grading's optional cutoffs), and a full copy needs them.
        fill = {key: getattr(read, key) for key in sorted(keys)}
        self._scope(table, entry.note_type_id, entry.card)["values"] = {
            **stored,
            **fill,
        }

    def _changed(
        self,
        section: Mapping[str, Any],
        table: dict[str, Any],
        pending: list[OverrideEntry],
        reads: Mapping[tuple[str, str], BaseModel],
    ) -> list[OverrideEntry]:
        """The scopes that, with ``table`` stored, read other than they read today."""
        after = NoteTypeSettings(
            self._model, {**section, OVERRIDES_KEY: table}, plugin_id=self._plugin_id
        )
        return [
            entry
            for entry in pending
            if self._fields(after.for_note_type(entry.note_type_id, entry.card))
            != self._fields(reads[(entry.note_type_id, entry.card)])
        ]

    def _fields(self, settings: BaseModel) -> dict[str, Any]:
        """Every field of ``settings`` as it reads (attributes: never-set ones included)."""
        return {name: getattr(settings, name) for name in self._model.__fields__}

    @staticmethod
    def _scope(table: dict[str, Any], note_type_id: str, card: str) -> dict[str, Any]:
        """The mutable scope dict of a readable entry (made a plain dict along the way)."""
        entry = table[note_type_id] = dict(table[note_type_id])
        if not card:
            entry["values"] = dict(entry["values"])
            return entry
        cards = entry["cards"] = dict(entry["cards"])
        scope = cards[card] = dict(cards[card])
        scope["values"] = dict(scope["values"])
        return scope
