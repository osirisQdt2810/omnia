"""A feature's form as it is edited for one note type: which rows, what they show, what is kept.

Only the fields a note type may have its own of are drawn (``ConfigField.per_note_type``). Each
row starts from the note type's own value, else the feature's (its "default" here); a row whose
value is not the default is marked, and only those values are stored for the note type (ADR-090).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from omnia.core.components.config.fields import ConfigField
from omnia.gui.shell.settings.form import panel_payload
from omnia.gui.shell.settings.form.values import as_json


class NoteTypePanel:
    """One feature's note-type form: its rows, their values, and the values worth storing.

    Args:
        fields: The feature's fields a note type may have its own of
            (:meth:`overridable`), in form order.
        defaults: The feature's own values (its form's), what a note type reads unless it has
            its own. A key it does not carry reads the field's default.
        override: The note type's own values as stored; keys this form does not draw are
            ignored.
    """

    def __init__(
        self,
        fields: Sequence[ConfigField],
        defaults: Mapping[str, Any],
        override: Mapping[str, Any],
    ) -> None:
        self._fields = list(fields)
        self._by_key = {field.key: field for field in self._fields}
        self._defaults = {
            field.key: as_json(defaults.get(field.key, field.default), field)
            for field in self._fields
        }
        self._override = {
            key: as_json(value, self._by_key[key])
            for key, value in override.items()
            if key in self._by_key
        }

    @staticmethod
    def overridable(fields: Sequence[ConfigField]) -> list[ConfigField]:
        """The fields a note type may have its own of, in form order."""
        return [field for field in fields if field.per_note_type]

    def owned_keys(self) -> dict[str, list[str]]:
        """Each row's key, and every setting it writes: a track writes its cutoffs and bands."""
        owned: dict[str, list[str]] = {}
        claimed: set[str] = set()
        for field in self._fields:
            spec = field.bands
            if spec is None or field.key not in spec.cutoffs:
                continue
            members = [
                key
                for key in (
                    field.key,
                    *(cutoff for cutoff in spec.cutoffs if cutoff != field.key),
                    *(band.key for band in spec.bands if band.key),
                )
                if key in self._by_key and key not in claimed
            ]
            owned[field.key] = members
            claimed |= set(members)
        rows = {
            field.key: owned.get(field.key, [field.key])
            for field in self._fields
            if field.key in owned or field.key not in claimed
        }
        return rows

    def values(self) -> dict[str, Any]:
        """What the form shows: the note type's own values over the feature's."""
        return {**self._defaults, **self._override}

    def payload(
        self,
        *,
        plugin_id: str,
        name: str,
        note_type: dict[str, str],
        stored: bool,
        **panel_kwargs: Any,
    ) -> dict[str, Any]:
        """The form's payload (``panel_payload``) and what note-type mode needs beside it.

        ``defaults`` (each setting's feature value, to mark a row that differs), ``owned``
        (:meth:`owned_keys`), ``noteType`` (``{id, name}``), ``stored`` (whether it has an entry
        now) and ``changed`` (the rows that differ now).
        """
        values = self.values()
        payload = panel_payload(
            plugin_id=plugin_id,
            name=name,
            fields=self._fields,
            values=values,
            **panel_kwargs,
        )
        owned = self.owned_keys()
        payload.update(
            defaults=self._defaults,
            owned=owned,
            noteType=note_type,
            stored=stored,
            changed=[
                row
                for row, keys in owned.items()
                if any(not _same(values[key], self._defaults[key]) for key in keys)
            ],
        )
        return payload

    def diff(self, posted: Mapping[str, Any]) -> dict[str, Any]:
        """The posted values worth storing: the drawn ones that are not the default."""
        return {
            key: value
            for key, value in posted.items()
            if key in self._by_key and not _same(value, self._defaults[key])
        }


def _same(left: Any, right: Any) -> bool:
    """Equal, with numbers compared within a rounding error (a slider's 0.1 + 0.2)."""
    numbers = (int, float)
    if (
        isinstance(left, numbers)
        and isinstance(right, numbers)
        and not isinstance(left, bool)
        and not isinstance(right, bool)
    ):
        return math.isclose(left, right, rel_tol=0.0, abs_tol=1e-9)
    return bool(left == right)
