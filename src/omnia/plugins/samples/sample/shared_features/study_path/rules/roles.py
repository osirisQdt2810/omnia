"""Which role each card plays: learn, practice or mock, by note type and card template.

Pure: no ``aqt``/``anki`` import.

The roles come from the feature's entry for each note type (the bundle's manifest presets them:
Learning Quiz learns, Interview Speaking practices, its Mock card is the mock interview). A note
type has one role; a card template may have its own (``card_roles``), which wins. A template a
note type renamed keeps the note type's role.
"""

from __future__ import annotations

import enum
from collections.abc import Mapping, Sequence
from typing import Any


class Role(enum.Enum):
    """What a card is for on the path (the value is what the settings store)."""

    NONE = "none"
    LEARN = "learn"
    PRACTICE = "practice"
    MOCK = "mock"

    @classmethod
    def read(cls, value: Any) -> Role:
        """The role ``value`` names; anything else (a newer build's role) is none."""
        try:
            return cls(str(value).strip().lower())
        except ValueError:
            return cls.NONE

    @property
    def gated(self) -> bool:
        """Whether cards of this role wait for something (practice and mock do)."""
        return self in (Role.PRACTICE, Role.MOCK)


class RoleMap:
    """``(note type id, card ord) -> role`` for the note types Study Path is on.

    Args:
        roles: Per note type id, its role and its templates' own roles by template name.
        templates: Per note type id, its card templates' names by ord.
    """

    def __init__(
        self,
        roles: Mapping[int, tuple[Role, Mapping[str, Role]]],
        templates: Mapping[int, Sequence[str]],
    ) -> None:
        self._roles = dict(roles)
        self._templates = {ntid: tuple(names) for ntid, names in templates.items()}

    @classmethod
    def of(
        cls,
        entries: Mapping[str, tuple[Any, Mapping[str, Any]]],
        note_types: Mapping[str, tuple[int, Sequence[str]]],
    ) -> RoleMap:
        """The map of ``entries`` (note type name -> its role and card roles, as stored).

        Args:
            entries: The feature's entries of the note types it is on.
            note_types: Each note type the collection has: its id and template names by ord.
                A note type the collection lacks is left out.
        """
        roles: dict[int, tuple[Role, Mapping[str, Role]]] = {}
        templates: dict[int, Sequence[str]] = {}
        for name, (role, card_roles) in entries.items():
            found = note_types.get(name)
            if found is None:
                continue
            ntid, names = found
            roles[ntid] = (
                Role.read(role),
                {str(t): Role.read(r) for t, r in dict(card_roles or {}).items()},
            )
            templates[ntid] = names
        return cls(roles, templates)

    def role(self, note_type_id: int, ord_: int) -> Role:
        """The role of card ``ord_`` of note type ``note_type_id`` (none outside the map)."""
        found = self._roles.get(note_type_id)
        if found is None:
            return Role.NONE
        role, cards = found
        names = self._templates.get(note_type_id, ())
        if 0 <= ord_ < len(names) and names[ord_] in cards:
            return cards[names[ord_]]
        return role

    def template(self, note_type_id: int, ord_: int) -> str:
        """The name of card template ``ord_`` of note type ``note_type_id`` (``""``: unknown)."""
        names = self._templates.get(note_type_id, ())
        return names[ord_] if 0 <= ord_ < len(names) else ""

    def note_type_ids(self) -> frozenset[int]:
        """The note types where some card plays a role."""
        return frozenset(
            ntid
            for ntid, (role, cards) in self._roles.items()
            if role is not Role.NONE or any(r is not Role.NONE for r in cards.values())
        )

    @property
    def is_empty(self) -> bool:
        """No card plays a role: nothing to sweep."""
        return not self.note_type_ids()
