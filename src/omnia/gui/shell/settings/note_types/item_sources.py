"""An ``item_sources`` setting on a scope's form: its rules' code, checked and previewed.

An ``item_sources`` field lists fields of the note type whose items count, each read by its
rules (``core/language/notes/items.ItemSource``). On a note type's or card's form its row needs
more than its value (:meth:`ItemSourceOps.decorate`): where to send its checks, the skeleton a
Python rule starts from, and each stored Python rule's code for its editor. A rule is checked
on the note type's notes before a save, as Memory Stages' Level-2 rules are
(:class:`~omnia.gui.shell.settings.form.controls.item_rules.RuleCheck`), a Python one stored in
the field's own ``user_files`` folder (:attr:`ConfigField.rules_folder`) once it passes; the
preview shows the items each source reads from one note.

No Qt; the collection is read through ``anki_compat`` only when the default note reader runs,
and the reader is injected in tests.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.language.notes.items import (
    ExtractionRule,
    Item,
    ItemReader,
    ItemSource,
)
from omnia.core.language.notes.items.custom_rules import CodeStore
from omnia.core.system import anki_compat
from omnia.gui.shell.settings.form.controls.item_rules import (
    NOTES,
    SKELETONS,
    RuleCheck,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.core.components.config.fields import ConfigField

logger = get_logger()

#: The two rules of a source, as stored and as the page names them.
_RULES = ("items", "answer_part")

#: Reads a note type's sample notes (by its name): each note's ``{field: value}``.
NoteReader = Callable[[str], list[dict[str, str]]]


def _sample_notes(note_type: str) -> list[dict[str, str]]:
    """Up to :data:`NOTES` notes of ``note_type``, picked at random (none when unreadable)."""
    try:
        names = anki_compat.note_type_field_names(note_type)
        rows = anki_compat.note_type_field_values(note_type, names, limit=NOTES)
    # Broad at this boundary: a check reads the collection, and any failure there must cost
    # the check's examples, never the settings page.
    except Exception:
        logger.exception("settings: could not read the notes of %r", note_type)
        return []
    return [values for _nid, values in rows]


class ItemSourceOps:
    """What a scope's form needs for its ``item_sources`` rows (see the module docstring).

    Args:
        user_files: The add-on's ``user_files`` folder (read when a rule is used).
        notes: Reads a note type's sample notes, by its name.
    """

    def __init__(
        self, user_files: Callable[[], Path], notes: NoteReader = _sample_notes
    ) -> None:
        self._user_files = user_files
        self._notes = notes

    def decorate(
        self, row: dict[str, Any], field: ConfigField, scope: Mapping[str, str]
    ) -> None:
        """Add to ``row`` (the field's payload) what its control needs.

        ``scope`` (``{id, noteType, card}``: the feature, the note type's id and the card) is
        what the control sends its ``item-rule`` / ``item-preview`` checks with;
        ``skeletons`` what a Python rule's editor starts with; ``ruleSources``, index for index
        with the value's tables, each rule's ``{source, missing}``: a Python rule's stored code
        and whether this computer lacks it (``""`` and false for any other rule).
        """
        rules = self._rules(field)
        row["scope"] = {
            "id": str(scope.get("id", "")),
            "noteType": str(scope.get("noteType", "")),
            "card": str(scope.get("card", "")),
        }
        row["skeletons"] = dict(SKELETONS)
        sources = []
        for entry in row.get("value") or []:
            table = entry if isinstance(entry, Mapping) else {}
            sources.append(
                {
                    kind: _editor_source(rules, ExtractionRule.of(table.get(kind)))
                    for kind in _RULES
                }
            )
        row["ruleSources"] = sources

    def check(
        self, field: ConfigField, note_type: str, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Check one source's rule on the first notes of ``note_type`` that fill its field.

        ``data``: ``field`` (the source's note field), ``kind`` (``items`` or
        ``answer_part``), ``rule`` (``{mode, pattern}`` or ``{mode, source}``) and ``items``
        (the source's stored Items rule, which an Answer part runs on). Answers as
        :meth:`RuleCheck.check` does; a Python rule that passes is stored in the field's
        ``rules_folder`` and answered as its stored rule (``{mode: "python", code: slug}``).
        """
        name = str(data.get("field", ""))
        posted = data.get("rule")
        fields = [
            note[name]
            for note in self._notes(note_type)
            if str(note.get(name, "") or "").strip()
        ]
        return self._rules(field).check(
            str(data.get("kind", "")),
            posted if isinstance(posted, Mapping) else {},
            fields,
            ExtractionRule.of(data.get("items")),
        )

    def preview(
        self, field: ConfigField, note_type: str, data: Mapping[str, Any]
    ) -> dict[str, Any]:
        """The items each source reads from one note of ``note_type``.

        Returns:
            ``{"sources": [{"field", "count", "items": [answer, ...]}]}``, index for index with
            ``data["sources"]`` (the tables on screen): each source's items in the first sample
            note that has any, as Voice Answer would hear them (their answer parts). A source
            with no field, or no note with items, has a count of 0.
        """
        posted = data.get("sources")
        entries = posted if isinstance(posted, list) else []
        notes = self._notes(note_type)
        reader = ItemReader.in_folder(self._user_files(), field.rules_folder)
        shown = []
        for entry in entries:
            source = ItemSource.of(entry)
            items: tuple[Item, ...] = ()
            if source is not None:
                read = (source.read(reader, note) for note in notes)
                items = next((found for found in read if found), ())
            shown.append(
                {
                    "field": source.field if source is not None else "",
                    "count": len(items),
                    "items": [item.answer for item in items],
                }
            )
        return {"sources": shown}

    def _store(self, field: ConfigField) -> CodeStore:
        return CodeStore(self._user_files() / field.rules_folder)

    def _rules(self, field: ConfigField) -> RuleCheck:
        return RuleCheck(self._store(field))


def _editor_source(rules: RuleCheck, rule: ExtractionRule) -> dict[str, Any]:
    """A rule's code for its editor, and whether this computer lacks it."""
    code, here = rules.source(rule)
    return {"source": code, "missing": not here}
