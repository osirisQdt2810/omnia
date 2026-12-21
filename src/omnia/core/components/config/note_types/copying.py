"""Copying one scope's own settings onto another scope of the same feature.

A scope is a note type, or one card (template) of it (ADR-098). A copy takes what the source
reads as its own (a card's copy over its note type's, as its form opens) and stores it as the
target's own full copy, through :meth:`NoteTypeOverrides.with_entry`: everything else stored is
kept (the target's other level, the other entries, keys this build does not know). Only a
stored source is copied (a scope with nothing of its own has nothing to copy), and a target
with settings of its own already is replaced only when asked (:meth:`ScopeCopy.replaces`).
A scope's on/off switch is not copied: a replaced target keeps its own.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any

from omnia.core.components.config.note_types.overrides import NoteTypeOverrides


@dataclass(frozen=True)
class Scope:
    """A note type (``card`` ``""``), or one card template of it, by the note type's id."""

    note_type_id: str
    card: str = ""


class ScopeCopy:
    """Copies the settings one scope has of its own onto another scope.

    Args:
        overrides: The feature's stored override map.
        known: The keys this build offers per note type.
    """

    def __init__(self, overrides: NoteTypeOverrides, known: frozenset[str]) -> None:
        self._overrides = overrides
        self._known = known

    def values_of(self, source: Scope) -> dict[str, Any]:
        """What ``source`` reads as its own: a card's copy over its note type's."""
        values = self._overrides.values_for(source.note_type_id)
        if source.card:
            values.update(self._overrides.values_for(source.note_type_id, source.card))
        return values

    def replaces(self, target: Scope) -> bool:
        """Whether ``target`` has settings of its own already (a copy would replace them)."""
        return self._overrides.has(target.note_type_id, target.card)

    def copy(self, source: Scope, target: Scope, target_name: str) -> dict[str, Any]:
        """The whole map with ``target`` holding ``source``'s settings.

        Args:
            source: The scope copied from; it must have settings of its own.
            target: The scope copied to.
            target_name: The target note type's name now, kept for display.

        Returns:
            A deep copy of the map to store under the overrides key.

        Raises:
            ValueError: ``source`` has nothing of its own, ``target`` is ``source``, or the
                target's stored cards are unreadable (kept as stored, never replaced).
        """
        if source == target:
            raise ValueError("a scope is not copied onto itself")
        if not self._overrides.has(source.note_type_id, source.card):
            raise ValueError("the source has no settings of its own")
        return self._overrides.with_entry(
            target.note_type_id,
            target_name,
            self.values_of(source),
            known=self._known,
            card=target.card,
        )

    @staticmethod
    def missing_fields(
        values: Mapping[str, Any],
        field_keys: Collection[str],
        target_fields: Collection[str],
    ) -> list[str]:
        """The field settings whose value names a field the target note type lacks.

        Args:
            values: The values copied.
            field_keys: The keys that name one note field, or several comma-joined.
            target_fields: The target note type's fields (empty: unknown, nothing is flagged).
        """
        if not target_fields:
            return []
        have = {str(name).casefold() for name in target_fields}
        missing = []
        for key in field_keys:
            names = [n.strip() for n in str(values.get(key) or "").split(",")]
            if any(name and name.casefold() not in have for name in names):
                missing.append(key)
        return missing
