"""A setting kept per note type: what the page draws for it, and how a save lands on it (pure).

Some settings only make sense per note type: which field holds a card's answer is a question
about one note type's fields. Such a setting is a ``{note type: entry}`` table in the plugin's
section, each entry a small table of its own keys, declared as one ``note_type_map`` field whose
``entry_fields`` describe an entry. The page draws it master–detail: the note types on one side,
the selected one's entry as a form on the other, its field pickers offering THAT note type's
fields.

:class:`NoteTypeMap` decides both halves of that:

* :meth:`NoteTypeMap.payload` — every note type the list can show: the stored ones first, each
  with its stored entry (a key it lacks shows the field's default), then the collection's other
  note types, each with the entry a new one would start with. Every entry's form is built in
  Python with its note type's fields, so which entries a field picker offers — and what happens
  to a field the note type no longer has — is decided once, by
  :class:`~omnia.gui.shell.settings.form.choices.field.FieldChoices`, never again in the page.
* :meth:`NoteTypeMap.merged` — what the page posts back, merged onto the STORED table. A dialog
  that rebuilt the table from what it drew would delete every entry it did not draw, and every
  key inside an entry that this build does not know (CONVENTIONS, "Config schema"; ADR-010).

An entry may hold a ``card_map``: the same table once more, by the note type's card templates
(:meth:`NoteTypeMap.cards_payload`), read back and merged the same way.

No Qt and no ``aqt``: what is offered and what is written are decisions about the learner's
data, tested headless; the page only draws and reads back.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.gui.shell.settings.form.choices.field import FieldChoices

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.fields import ConfigField
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

#: Builds one entry's form: ``(entry values, the note type's fields, its name) -> field
#: payloads``. The settings panel supplies it, so an entry's rows are drawn exactly like the
#: form's own.
EntryForm = Callable[[Mapping[str, Any], Sequence[str], str], list[dict[str, Any]]]

#: The kind this module draws and merges, and the one inside its entries.
KIND = "note_type_map"
CARDS = "card_map"


class NoteTypeMap:
    """One declared per-note-type map: its page payload, and the merge of a posted edit.

    Args:
        field: The ``note_type_map`` field; its ``entry_fields`` describe one entry.
    """

    def __init__(self, field: ConfigField) -> None:
        self._field = field

    # --- what the page draws ------------------------------------------------------------
    def payload(
        self,
        stored: Any,
        choices: Optional[CollectionChoices],
        entry_form: EntryForm,
        fresh: Optional[Callable[[Sequence[str]], Mapping[str, Any]]] = None,
    ) -> dict[str, Any]:
        """The map's rows, as the page needs them.

        Args:
            stored: The stored table, as read (anything that is not a table reads as empty).
            choices: The collection's note types and their fields; without it only the stored
                note types are listed, each marked as not in this collection.
            entry_form: Builds one entry's form (see :data:`EntryForm`).
            fresh: The entry a note type starts with when it is added, from its fields; the
                declared defaults when not given (see :meth:`_fresh`).

        Returns:
            ``{"noteTypes": [{"name", "stored", "inCollection", "fields"}]}``: the stored note
            types in their stored order, then the collection's others, sorted as it lists them.
            An entry that is not a table is not listed (nothing in it can be drawn); a save
            keeps it as it is.
        """
        table = self.entries(stored)
        known = choices.note_types if choices is not None else ()
        listed = [(name, entry, True) for name, entry in table.items()]
        start = fresh or self._fresh
        listed.extend(
            (name, start(_fields_of(choices, name)), False)
            for name in known
            if name not in table
        )
        rows = []
        for name, entry, is_stored in listed:
            row: dict[str, Any] = {
                "name": name,
                "stored": is_stored,
                "inCollection": name in known,
            }
            row["fields"] = entry_form(
                self.values(entry), _fields_of(choices, name), name
            )
            rows.append(row)
        return {"noteTypes": rows}

    def cards_payload(
        self,
        stored: Any,
        choices: Optional[CollectionChoices],
        entry_form: EntryForm,
        note_type: str,
    ) -> dict[str, Any]:
        """The rows of a ``card_map`` in ``note_type``'s entry: its stored cards first, then its
        other card templates, each with the entry a new one starts with. As :meth:`payload`.
        """
        cards = choices.templates_of(note_type) if choices is not None else ()
        fields = _fields_of(choices, note_type)
        table = self.entries(stored)
        listed = [
            *((name, entry, True) for name, entry in table.items()),
            *(
                (name, self._fresh(fields), False)
                for name in cards
                if name not in table
            ),
        ]
        return {
            "noteTypes": [
                {
                    "name": name,
                    "stored": is_stored,
                    "inCollection": name in cards,
                    "fields": entry_form(self.values(entry), fields, note_type),
                }
                for name, entry, is_stored in listed
            ]
        }

    @staticmethod
    def entries(stored: Any) -> dict[str, Mapping[str, Any]]:
        """The stored note types whose entry is a table, in their stored order."""
        if not isinstance(stored, Mapping):
            return {}
        return {
            str(name): entry
            for name, entry in stored.items()
            if isinstance(entry, Mapping)
        }

    def values(self, entry: Mapping[str, Any]) -> dict[str, Any]:
        """Every declared key of ``entry``, a model choice's other halves with it; one it lacks
        shows the field's default."""
        values = {
            field.key: entry.get(field.key, field.default)
            for field in self._field.entry_fields
        }
        for field in self._field.entry_fields:
            values.update({half: entry.get(half, "") for half in field.halves})
        return values

    def _fresh(self, note_fields: Sequence[str]) -> dict[str, Any]:
        """The entry a note type starts with when it is added to the map.

        Each key's default, where this note type can hold it: a field default the note type
        does not have starts blank instead, so a new entry never opens on a field it lacks.
        """
        values: dict[str, Any] = {}
        for field in self._field.entry_fields:
            default = field.default
            if field.kind == "note_field":
                default = default if default in note_fields else ""
            elif field.kind == "note_fields":
                kept = (n for n in FieldChoices.split(default) if n in note_fields)
                default = ", ".join(kept)
            values[field.key] = default
        return values

    # --- what a save writes -------------------------------------------------------------
    def merged(self, stored: Any, posted: Any) -> dict[str, Any]:
        """``posted`` merged onto the stored table.

        Args:
            stored: The table as stored now (the raw section's value).
            posted: What the page sent: ``{"entries": {note type: {key: value}}, "removed":
                [note type, …]}``. Anything else changes nothing.

        Returns:
            The table to store. A note type the page did not send is kept, entry and all; a
            removed one is deleted; a sent one is written onto its stored entry, so a key this
            build does not draw survives. Only the entry's declared keys are written. A blank
            is dropped from the entry when blank is also the field's default (the key's
            absence then reads the same, here and on an older build, which reads its own
            default); a blank that differs from the default is a choice, and is kept.
        """
        table = dict(stored) if isinstance(stored, Mapping) else {}
        if not isinstance(posted, Mapping):
            return table
        for name in _names(posted.get("removed")):
            table.pop(name, None)
        edits = posted.get("entries")
        for name, values in edits.items() if isinstance(edits, Mapping) else ():
            if not isinstance(name, str) or not name.strip():
                continue
            if not isinstance(values, Mapping):
                continue
            current = table.get(name)
            entry = dict(current) if isinstance(current, Mapping) else {}
            self._merge_values(entry, values)
            table[name] = entry
        return table

    def changed(self, stored: Any, posted: Any) -> dict[str, Any]:
        """``posted`` without what is stored already: the page reads back every listed entry,
        and one nobody touched must not be written out in full."""
        table = stored if isinstance(stored, Mapping) else {}
        edit = posted if isinstance(posted, Mapping) else {}
        entries = edit.get("entries")
        return {
            "entries": {
                name: values
                for name, values in (
                    entries.items() if isinstance(entries, Mapping) else ()
                )
                if not self._is_stored(table.get(name), values)
            },
            "removed": [name for name in _names(edit.get("removed")) if name in table],
        }

    def changes(self, stored: Any, posted: Any) -> bool:
        """Whether ``posted`` says anything the ``stored`` table does not."""
        return any(self.changed(stored, posted).values())

    def _is_stored(self, entry: Any, values: Any) -> bool:
        if not isinstance(entry, Mapping) or not isinstance(values, Mapping):
            return False
        shown = self.values(entry)
        return all(shown.get(key) == value for key, value in values.items())

    def _merge_values(self, entry: dict[str, Any], values: Mapping[str, Any]) -> None:
        """Write the posted ``values`` of the declared keys into ``entry`` (one setup)."""
        for field in self._field.entry_fields:
            if field.kind == CARDS and field.key in values:
                cards = NoteTypeMap(field)
                stored, edit = entry.get(field.key), values[field.key]
                if cards.changes(stored, edit):
                    entry[field.key] = cards.merged(stored, cards.changed(stored, edit))
            elif field.key in values:
                _put(entry, field, values[field.key])
            for half in field.halves:
                if half in values and str(values[half] or "").strip():
                    entry[half] = str(values[half])
                elif half in values:
                    entry.pop(half, None)

    @classmethod
    def merge_posted(
        cls,
        fields: Iterable[ConfigField],
        stored_section: Mapping[str, Any],
        values: Mapping[str, Any],
    ) -> dict[str, Any]:
        """A posted form's values, each map in it merged onto the stored section's.

        Args:
            fields: The form's declared fields.
            stored_section: The plugin's section as stored now (``raw_section``).
            values: What the page posted for the form.

        Returns:
            ``values`` with every ``note_type_map`` key replaced by its merged table.
        """
        merged = dict(values)
        for field in fields:
            if field.kind == KIND and field.key in merged:
                merged[field.key] = cls(field).merged(
                    stored_section.get(field.key), merged[field.key]
                )
        return merged


def _fields_of(choices: Optional[CollectionChoices], name: str) -> tuple[str, ...]:
    return choices.fields_of(name) if choices is not None else ()


def _names(value: Any) -> list[str]:
    """The note type names of a posted list (anything else names none)."""
    if not isinstance(value, list):
        return []
    return [name for name in value if isinstance(name, str)]


def _put(entry: dict[str, Any], field: ConfigField, value: Any) -> None:
    """Write one posted value into ``entry`` (see :meth:`NoteTypeMap.merged`)."""
    if value is None:
        return
    if field.kind == "bool":
        entry[field.key] = bool(value)
        return
    if field.kind in ("int", "float"):
        # Written as posted: the section's own model validates it before anything is stored.
        entry[field.key] = value
        return
    text = str(value)
    if not text.strip() and field.default in ("", None):
        entry.pop(field.key, None)
        return
    entry[field.key] = text
