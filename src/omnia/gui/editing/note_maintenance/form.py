"""Note Maintenance's settings as its page edits them: what it draws, and what Save writes (pure).

The page (:mod:`.page`) lists the note types a maintenance run covers and, for the selected one,
its tasks — in run order, each with its tick — and the selected task's options, every field
option a dropdown of THAT note type's real fields. This module decides both halves:

* what the page draws (:meth:`NoteMaintenanceForm.payload`, :meth:`NoteMaintenanceForm.note_type`):
  each option's control is decided by the settings page's own rules
  (:func:`~omnia.gui.shell.settings.form.field_payload`), and a ``{source: target}`` field map
  is two columns of field pickers;
* what a save writes (:meth:`NoteMaintenanceForm.save`; the page saves each change as it is
  made, its whole edit each time).

Two things it must never do, both of which the old dialog did once (CONVENTIONS Part 2):

* rebuild a stored map from what this build knows. It reads the RAW section and merges onto it
  (:mod:`~omnia.plugins.editing.note_maintenance.planning.settings_merge`), so a note type this collection
  does not have, a task a newer Omnia added, an option no control knows and an entry that is not
  a table all survive a save;
* drop a field value the note type no longer has: it is kept and shown as a stale entry
  (:class:`~omnia.gui.shell.settings.form.choices.field.FieldChoices`).

A note type merely LOOKED at is not configured: only one the learner listed, changed, or that
already holds settings is written. The page reports what the learner did; whether that changes
anything is decided here.

No ``aqt``/``anki``: the collection is read through the ``reader`` given.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Optional, Protocol

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t, tr
from omnia.gui.shell.settings.form import HelpText, field_payload
from omnia.gui.shell.settings.form.choices.field import FieldChoices
from omnia.plugins.editing.note_maintenance.planning.note_types import NoteTypeScope
from omnia.plugins.editing.note_maintenance.planning.runner import in_run_order
from omnia.plugins.editing.note_maintenance.planning.settings_merge import (
    NoteTypeSectionMerge,
    OptionRow,
    TaskOptions,
    TaskSectionMerge,
)
from omnia.plugins.editing.note_maintenance.tasks.contract import (
    MaintenanceTask,
    OptionKind,
)
from omnia.plugins.editing.note_maintenance.tasks.registry import build_tasks

logger = get_logger("note_maintenance")

PLUGIN_ID = "note_maintenance"

#: Gap between consecutive tasks' stored ``order``. Spaced rather than 0,1,2… so a task section
#: this build does not register (synced from a newer Omnia, keeping its own stored order) lands
#: between neighbours instead of tying with one of them.
ORDER_STEP = 10

#: A field map's blank target: the source field is rewritten in place.
IN_PLACE = Text("(rewrite the source field)", "(ghi đè field nguồn)")


class NoteTypeReader(Protocol):
    """What the form reads from the collection."""

    def note_types(self) -> list[str]:
        """Every note type's name."""
        ...

    def fields(self, name: str) -> list[str]:
        """``name``'s fields, in order (none for a note type the collection lacks)."""
        ...


class NoteMaintenanceForm:
    """Note Maintenance's settings as one page edits them, read from what is stored now.

    Args:
        repo: The ``ConfigRepository`` (read now; written by :meth:`save`).
        reader: Reads the collection's note types and their fields.
    """

    def __init__(self, repo: Any, reader: NoteTypeReader) -> None:
        self._repo = repo
        self._reader = reader
        # Raw, not typed: the typed read is all-or-nothing, and ONE unreadable value would make
        # a save start from an empty map and write this build's world over everything stored.
        section = repo.raw_section(PLUGIN_ID)
        self._stored_note_types = _table(section.get("note_types"))
        # The pre-note-type global map. Never rewritten (an older Omnia still runs it) and never
        # run here — only offered as the starting point for a note type with no tasks of its own.
        self._legacy_tasks = _table(section.get("tasks"))
        self._scope = NoteTypeScope(self._stored_note_types)
        self._collection = reader.note_types()
        known = {name.strip().lower() for name in self._collection}
        self._missing = [
            name for name in self._scope.names if name.strip().lower() not in known
        ]
        self._names = list(self._collection) + self._missing

    # --- what the page draws -------------------------------------------------------------
    def payload(self) -> dict[str, Any]:
        """The note types: the collection's, the chosen ones, and those it lacks."""
        return {
            "noteTypes": {
                "collection": list(self._collection),
                "chosen": self.chosen_on_open(),
                "missing": list(self._missing),
            }
        }

    def chosen_on_open(self) -> list[str]:
        """The note types listed when the page opens: every enabled stored entry."""
        return [name for name in self._names if self._scope.is_enabled(name)]

    def note_type(self, name: str) -> dict[str, Any]:
        """One note type's tasks, in run order, each with its tick and its options.

        Returns:
            ``{"name", "missing", "tasks": [{"id", "name", "description", "enabled",
            "options": [option]}]}``; an option is the settings page's field payload (its
            ``control`` decided by its rules), or a field map: ``{"key", "label", "help",
            "control": "field_map", "rows": [{"source", "target"}], "sources", "targets"}``,
            each picker's entries ``{"value", "label", "stale"}``.
        """
        fields = self._reader.fields(name)
        fresh = self._fresh_fields(name)
        return {
            "name": name,
            "missing": name in self._missing,
            "tasks": [
                _task(task, fields, ticked=_starts_ticked(task, fresh))
                for task in in_run_order(build_tasks(self._task_sections_for(name)))
            ],
        }

    def _fresh_fields(self, note_type: str) -> Optional[Sequence[str]]:
        """``note_type``'s fields when it has no tasks of its own yet, else None.

        Its tasks then start from the shipped (or legacy) map, whose options name example
        fields ("Synonyms", "First Example"): a task naming a field this note type lacks would
        find nothing, so it starts unticked rather than ticked for nothing.
        """
        if self._scope.task_sections(note_type):
            return None
        return self._reader.fields(note_type)

    def _task_sections_for(self, note_type: str) -> dict[str, Any]:
        """The task map to show for ``note_type``: its own, or the legacy global one as a seed."""
        stored = self._scope.task_sections(note_type)
        return stored if stored else dict(self._legacy_tasks)

    # --- what a save writes -------------------------------------------------------------
    def save(
        self,
        posted: Mapping[str, Any],
        *,
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> dict[str, Any]:
        """Write the note-type map back; the rest of the section is left as stored.

        Args:
            posted: The page's edit: ``{"chosen": [note type], "noteTypes": {note type:
                {"tasks": [{"id", "enabled", "options": {option: value}}]}}}``, the latter only
                for the note types the page opened, each task in the order the list shows.
            before_write: Called with the values about to be written, just before they are
                (the settings window remembers what they replace, for its Undo).

        Returns:
            ``{"saved": True}``, or ``{"error": message}`` when nothing could be written.
        """
        values = {"note_types": self._note_types_to_save(posted)}
        if before_write is not None:
            before_write(values)
        try:
            self._repo.update_section(PLUGIN_ID, values)
        # Broad at the UI boundary: what a failed write raises depends on the storage backend
        # (an Anki backend error, OSError, a ValidationError on reload); narrowing would report
        # a failed save as a successful one.
        except Exception as exc:
            logger.exception("note_maintenance: could not save settings")
            return {
                "error": t(
                    "Could not save the Note Maintenance settings: {error}",
                    "Không lưu được cài đặt Note Maintenance: {error}",
                    error=exc,
                )
            }
        return {"saved": True}

    def _note_types_to_save(self, posted: Mapping[str, Any]) -> dict[str, Any]:
        """The whole ``note_types`` map: what was stored, updated with what changed.

        Only note types the learner actually touched are written: a listed one, one whose tasks
        they CHANGED, or one that already holds settings (which may just have been removed from
        the list). A listed one saves its whole task map even when untouched: for a note type
        with no settings of its own that map is the legacy seed, and listing it is what carries
        an upgrade's configuration over.
        """
        chosen_posted = posted.get("chosen")
        chosen = {
            str(name).strip().lower()
            for name in (chosen_posted if isinstance(chosen_posted, list) else [])
        }
        states = posted.get("noteTypes")
        states = states if isinstance(states, Mapping) else {}
        merge = NoteTypeSectionMerge(self._stored_note_types)
        for name in self._names:
            ticked = name.strip().lower() in chosen
            state = states.get(name)
            opened = isinstance(state, Mapping)
            stored_tasks = self._task_sections_for(name)
            fresh = self._fresh_fields(name)
            tasks = self.task_map(stored_tasks, state, fresh=fresh) if opened else None
            touched = opened and tasks != self.task_map(stored_tasks, None, fresh=fresh)
            if not ticked and not touched and not self._scope.is_configured(name):
                continue
            merge.apply(
                # Under the STORED spelling where there is one, so listing a note type cannot
                # fork its settings into a second entry differing only in case.
                self._scope.stored_name(name) or name,
                enable=ticked,
                tasks=tasks,
            )
        return merge.result()

    @staticmethod
    def task_map(
        stored_tasks: Mapping[str, Any],
        state: Optional[Mapping[str, Any]],
        *,
        fresh: Optional[Sequence[str]] = None,
    ) -> dict[str, Any]:
        """One note type's ``tasks`` map to persist: what was stored, with the page's edit.

        ``order`` comes from the list POSITION (row 1 is 10, row 2 is 20…), never from a number
        anyone typed. Without a ``state`` it is the map as the page opened it: what an untouched
        note type would save. ``fresh`` is the note type's fields when it has no tasks of its
        own (:meth:`_fresh_fields`): a task the page did not post a tick for starts as shown.
        """
        tasks = in_run_order(build_tasks(dict(stored_tasks)))
        by_id = {task.task_id: task for task in tasks}
        posted = state.get("tasks") if state is not None else None
        rows = [
            entry
            for entry in (posted if isinstance(posted, list) else [])
            if isinstance(entry, Mapping) and entry.get("id") in by_id
        ]
        shown = list(dict.fromkeys(str(entry["id"]) for entry in rows))
        order = shown + [task.task_id for task in tasks if task.task_id not in shown]
        edits = {str(entry["id"]): entry for entry in rows}
        merge = TaskSectionMerge(dict(stored_tasks))
        for row, task_id in enumerate(order):
            task = by_id[task_id]
            edit = edits.get(task_id, {})
            options = TaskOptions(task.config)
            values = edit.get("options")
            values = values if isinstance(values, Mapping) else {}
            enabled = edit.get("enabled")
            merge.apply(
                task_id,
                enable=(
                    enabled
                    if isinstance(enabled, bool)
                    else _starts_ticked(task, fresh)
                ),
                order=(row + 1) * ORDER_STEP,
                options={
                    **options.passthrough,
                    **{
                        option.name: _read(option, values.get(option.name))
                        for option in options.rows
                    },
                },
            )
        return merge.result()


def _task(
    task: MaintenanceTask, fields: Sequence[str], *, ticked: bool
) -> dict[str, Any]:
    """One task as the page lists it: its words, its tick, and its options."""
    options = TaskOptions(task.config)
    return {
        "id": task.task_id,
        "name": tr(task.name) or task.task_id,
        "description": tr(task.description),
        "enabled": ticked,
        "options": [_option(row, options, fields) for row in options.rows],
    }


def _starts_ticked(task: MaintenanceTask, fresh: Optional[Sequence[str]]) -> bool:
    """Whether ``task`` is ticked: as stored, or, for a note type with no tasks of its own
    (``fresh``: its fields), only when every field its options name is one of them."""
    if not task.is_enabled or fresh is None:
        return task.is_enabled
    return all(name in fresh for name in _named_fields(task))


def _named_fields(task: MaintenanceTask) -> list[str]:
    """Every field ``task``'s options name: its field pickers and both sides of its maps."""
    named: list[str] = []
    for row in TaskOptions(task.config).rows:
        if row.kind is OptionKind.NOTE_FIELD and isinstance(row.value, str):
            named.append(row.value)
        elif row.kind is OptionKind.FIELD_MAP and isinstance(row.value, Mapping):
            named.extend(str(name) for pair in row.value.items() for name in pair)
    return [name for name in named if name.strip()]


def _option(
    row: OptionRow, options: TaskOptions, fields: Sequence[str]
) -> dict[str, Any]:
    """One option of one task, as the page draws it."""
    if row.kind is OptionKind.FIELD_MAP:
        info = options.model.__fields__[row.name].field_info
        mapping = row.value if isinstance(row.value, Mapping) else {}
        sources = FieldChoices(fields)
        targets = FieldChoices(fields, blank_label=tr(IN_PLACE))
        return {
            "key": row.name,
            "label": tr(info.title) or row.name.replace("_", " ").capitalize(),
            # One line under it, the whole description behind its ⓘ, as every option.
            **HelpText(tr(info.description)).payload(),
            "control": "field_map",
            "rows": [
                {"source": str(source), "target": str(target or "")}
                for source, target in mapping.items()
            ],
            "sources": [_entry(e) for e in sources.entries("")],
            "targets": [_entry(e) for e in targets.entries("")],
            "stale": {
                str(value): _entry(sources.entries(str(value))[-1])
                for pair in mapping.items()
                for value in pair
                if value and str(value) not in fields
            },
        }
    assert row.field is not None  # a scalar row always has its descriptor
    return field_payload(row.field, row.value, note_fields=fields)


def _entry(entry: Any) -> dict[str, Any]:
    return {"value": entry.value, "label": entry.label, "stale": entry.is_stale}


def _read(row: OptionRow, posted: Any) -> Any:
    """The value to store for ``row`` from what the page posted; as stored when it is unusable."""
    if posted is None:
        return row.value
    if row.kind is OptionKind.FIELD_MAP:
        if not isinstance(posted, Mapping):
            return row.value
        # A row with no source field reads nothing: it is dropped, as the old table did.
        return {str(k): str(v or "") for k, v in posted.items() if str(k)}
    field = row.field
    kind = field.kind if field is not None else ""
    if kind == "bool":
        return posted if isinstance(posted, bool) else row.value
    if kind in ("int", "float"):
        if isinstance(posted, bool) or not isinstance(posted, (int, float)):
            return row.value
        if not math.isfinite(float(posted)):
            return row.value
        number = float(posted)
        if field is not None and field.minimum is not None:
            number = max(number, float(field.minimum))
        if field is not None and field.maximum is not None:
            number = min(number, float(field.maximum))
        return round(number) if kind == "int" else number
    return posted if isinstance(posted, str) else row.value


def _table(value: Any) -> dict[str, Any]:
    """``value`` as a dict, or ``{}`` when it is absent or is not a table."""
    return dict(value) if isinstance(value, dict) else {}
