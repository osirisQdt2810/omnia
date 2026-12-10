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

A map declared ``by_card`` keeps each entry per card template (ADR-095,
:class:`~omnia.core.components.config.note_types.CardSetups`): a row then carries ``cards``, one
form per card it can tick (All cards, each of the note type's card templates, and a stored card
the note type no longer has), and a posted entry is ``{"cards": {card: values}, "unticked":
[card, …]}``, merged onto the entry's ``cards`` table. An entry from before cards reads as All
cards; its top-level keys are kept as stored, for an older build.

No Qt and no ``aqt``: what is offered and what is written are decisions about the learner's
data, tested headless; the page only draws and reads back.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.config.note_types import ALL_CARDS, CARDS_KEY, CardSetups
from omnia.core.language.i18n import Text, tr
from omnia.gui.shell.settings.form.choices.field import FieldChoices

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.fields import ConfigField
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

#: Builds one entry's form: ``(entry values, the note type's fields) -> field payloads``. The
#: settings panel supplies it, so an entry's rows are drawn exactly like the form's own.
EntryForm = Callable[[Mapping[str, Any], Sequence[str]], list[dict[str, Any]]]

#: The kind this module draws and merges.
KIND = "note_type_map"
#: How the one setup for every card is named on its chip.
_ALL_CARDS_LABEL = Text("All cards", "Tất cả thẻ")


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
            keeps it as it is. A ``by_card`` map's rows carry ``cards`` (:meth:`_cards`)
            instead of ``fields``.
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
            note_fields = _fields_of(choices, name)
            if self._field.by_card:
                setups = CardSetups.of(entry) if is_stored else CardSetups()
                templates = choices.templates_of(name) if choices is not None else ()
                row["cards"] = self._cards(
                    setups, templates, entry_form, note_fields, start(note_fields)
                )
            else:
                row["fields"] = entry_form(self._values(entry), note_fields)
            rows.append(row)
        return {"noteTypes": rows}

    def _cards(
        self,
        setups: CardSetups,
        templates: Sequence[str],
        entry_form: EntryForm,
        note_fields: Sequence[str],
        fresh: Mapping[str, Any],
    ) -> list[dict[str, Any]]:
        """Every card a note type's row can tick, each with its form.

        All cards first, then the note type's card templates in its order, then a stored card
        the note type no longer has (``stale``, kept as it is). A ticked card's form starts
        from its stored setup; any other from ``fresh``, the entry a new one starts with.
        """
        keys = [ALL_CARDS, *templates]
        keys += [key for key in setups.setups if key not in keys]
        cards = []
        for key in keys:
            setup = setups.setups.get(key)
            cards.append(
                {
                    "key": key,
                    "label": tr(_ALL_CARDS_LABEL) if key == ALL_CARDS else key,
                    "all": key == ALL_CARDS,
                    "ticked": setup is not None,
                    "stale": key != ALL_CARDS and key not in templates,
                    "fields": entry_form(
                        self._values(setup) if setup is not None else dict(fresh),
                        note_fields,
                    ),
                }
            )
        return cards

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

    def _values(self, entry: Mapping[str, Any]) -> dict[str, Any]:
        """Every declared key of ``entry``; one it lacks shows the field's default."""
        return {
            field.key: entry.get(field.key, field.default)
            for field in self._field.entry_fields
        }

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
            if self._field.by_card:
                self._merge_cards(entry, values, stored=isinstance(current, Mapping))
            else:
                self._merge_values(entry, values)
            table[name] = entry
        return table

    def _merge_values(self, entry: dict[str, Any], values: Mapping[str, Any]) -> None:
        """Write the posted ``values`` of the declared keys into ``entry`` (one setup)."""
        for field in self._field.entry_fields:
            if field.key in values:
                _put(entry, field, values[field.key])

    def _merge_cards(
        self, entry: dict[str, Any], posted: Mapping[str, Any], *, stored: bool
    ) -> None:
        """Merge a posted ``{"cards": {card: values}, "unticked": [card]}`` onto ``entry``.

        Onto the entry's ``cards`` table, or the All cards setup a ``stored`` entry from
        before cards reads as; a card not sent is kept, an unticked one is dropped, a sent one
        is written onto its stored setup (so its unknown keys survive).
        """
        known = CardSetups.of(entry).setups if stored else {}
        setups = {key: dict(setup) for key, setup in known.items()}
        for key in _names(posted.get("unticked")):
            setups.pop(key, None)
        cards = posted.get("cards")
        for key, values in cards.items() if isinstance(cards, Mapping) else ():
            if not isinstance(key, str) or not key.strip():
                continue
            if not isinstance(values, Mapping):
                continue
            setup = setups.get(key, {})
            self._merge_values(setup, values)
            setups[key] = setup
        table = entry.get(CARDS_KEY)
        if isinstance(table, Mapping):
            # A card whose setup this build cannot read is kept as it is.
            kept = {k: v for k, v in table.items() if not isinstance(v, Mapping)}
            setups = {**kept, **setups}
        entry[CARDS_KEY] = setups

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
