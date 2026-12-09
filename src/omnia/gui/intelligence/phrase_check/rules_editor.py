"""The rules list of Phrase Check's pane: what it draws, and what a save or a delete writes.

Each rule reads one field of a note type and writes the fixed sentence into another
(:class:`~omnia.plugins.intelligence.phrase_check.fixing.rules.FixRule`). The page lists them,
and adds, edits and deletes one at a time, its field pickers offering the chosen note type's
fields. This module decides both halves (:class:`RulesEditor`):

* what the page draws (:meth:`RulesEditor.payload`): every readable rule with its place in the
  stored list, and whether its note type or a field it names is missing from this collection;
* what a save writes (:meth:`RulesEditor.save`, :meth:`RulesEditor.delete`): checked first — a
  note type and two different fields it has, no other rule writing that field — then merged
  onto the STORED list (:class:`~omnia.plugins.intelligence.phrase_check.fixing.rules.RuleBook`),
  so an entry or a key this build does not draw survives (CONVENTIONS, "Config schema").

No ``aqt``/``anki``: the collection is read through the ``reader`` given.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional, Protocol

from omnia.core.language.i18n import Text, t, tr
from omnia.plugins.intelligence.phrase_check.fixing import (
    WHEN_FILLED,
    WHEN_FILLED_LABELS,
    WRITE_LABELS,
    WRITES,
    FixRule,
    RuleBook,
)

PLUGIN_ID = "phrase_check"
#: The settings key the rules are stored under.
RULES_KEY = "rules"


class NoteTypeReader(Protocol):
    """What the editor reads from the collection."""

    def note_types(self) -> list[str]:
        """Every note type's name."""
        ...

    def fields(self, name: str) -> list[str]:
        """``name``'s fields, in order (none for a note type the collection lacks)."""
        ...


class RulesEditor:
    """Phrase Check's rules as its pane edits them, read from what is stored now.

    Args:
        repo: The ``ConfigRepository``: read per call, written by a save or a delete.
        reader: The collection's note types and fields.
        before_write: Called with the values a write is about to store, before it stores them
            (the settings window remembers what they replace, for its Undo).
    """

    def __init__(
        self,
        repo: Any,
        reader: NoteTypeReader,
        *,
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> None:
        self._repo = repo
        self._reader = reader
        self._before_write = before_write

    # --- what the page draws ----------------------------------------------------------
    def payload(self) -> dict[str, Any]:
        """The rules list, the note types to pick from, and the choices a rule offers."""
        note_types = self._reader.note_types()
        return {
            "rules": [
                self._row(index, rule, note_types)
                for index, rule in self._book().entries()
            ],
            "noteTypes": note_types,
            "writes": [{"value": v, "label": tr(WRITE_LABELS[v])} for v in WRITES],
            "whenFilled": [
                {"value": v, "label": tr(WHEN_FILLED_LABELS[v])} for v in WHEN_FILLED
            ],
        }

    def fields(self, note_type: str) -> list[str]:
        """``note_type``'s fields, for the editor's two pickers."""
        return self._reader.fields(note_type)

    def _row(self, index: int, rule: FixRule, note_types: list[str]) -> dict[str, Any]:
        problem = (
            Text(
                "There is no note type {name} in this collection.",
                "Bộ sưu tập này không có note type {name}.",
            ).format(name=rule.note_type)
            if rule.note_type not in note_types
            else rule.problem(self._reader.fields(rule.note_type))
        )
        return {
            "index": index,
            **rule.to_raw(),
            "writeLabel": tr(WRITE_LABELS[rule.write]),
            "whenLabel": tr(WHEN_FILLED_LABELS[rule.when_filled]),
            "problem": tr(problem) if problem else "",
        }

    # --- what a save writes -----------------------------------------------------------
    def save(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Add a rule (no ``index``) or write over the one at ``index``.

        Returns:
            ``{"saved": True, "payload": …}``, or ``{"error": …}`` with why nothing was saved.
        """
        rule = FixRule(
            note_type=str(data.get("note_type") or "").strip(),
            source_field=str(data.get("source_field") or "").strip(),
            dest_field=str(data.get("dest_field") or "").strip(),
            write=_choice(data.get("write"), WRITES),
            when_filled=_choice(data.get("when_filled"), WHEN_FILLED),
        )
        index = _index(data.get("index"))
        book = self._book()
        problem = self._problem(rule) or book.conflict(rule, index)
        if problem:
            return {"error": tr(problem)}
        self._write(book.saved(rule, index))
        return {"saved": True, "payload": self.payload()}

    def delete(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Delete the rule at ``index``; nothing to delete is no error."""
        index = _index(data.get("index"))
        if index is None:
            return {"error": t("Nothing to delete.", "Không có gì để xóa.")}
        self._write(self._book().removed(index))
        return {"saved": True, "payload": self.payload()}

    def _problem(self, rule: FixRule) -> Optional[str]:
        if rule.note_type and rule.note_type not in self._reader.note_types():
            return Text(
                "There is no note type {name} in this collection.",
                "Bộ sưu tập này không có note type {name}.",
            ).format(name=rule.note_type)
        fields = self._reader.fields(rule.note_type) if rule.note_type else None
        return rule.problem(fields)

    def _book(self) -> RuleBook:
        return RuleBook(self._repo.raw_section(PLUGIN_ID).get(RULES_KEY))

    def _write(self, rules: list[Any]) -> None:
        values = {RULES_KEY: rules}
        if self._before_write is not None:
            self._before_write(values)
        self._repo.update_section(PLUGIN_ID, values)


def _choice(value: Any, offered: tuple[str, ...]) -> str:
    """``value`` when it is one of ``offered``, else the first (the default)."""
    text = str(value or "")
    return text if text in offered else offered[0]


def _index(value: Any) -> Optional[int]:
    """A posted index (a non-negative int, not a bool), or None for a new rule."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return int(value)
