"""Note Maintenance's planning: plan a run, preview it, merge its settings.

* :mod:`.runner` — notes + tasks → a :class:`ChangePlan` (never writes);
* :mod:`.note_types` — a note's type → the settings it gets, and the planner over many types;
* :mod:`.preview` — the plan as the preview dialog's model;
* :mod:`.diff` — the plan rendered as an inline HTML diff;
* :mod:`.settings_merge` — the settings form's rows, merged onto the stored section so nothing
  this build cannot draw is lost.

Modules:

- ``diff``: Render a :class:`~omnia.plugins.editing.note_maintenance.planning.runner.NoteChange`
  as an inline HTML diff.
- ``note_types``: Which maintenance settings a note gets: the per-note-type map, resolved and
  planned.
- ``preview``: The reviewable selection over a :class:`ChangePlan` — what the preview shows and
  keeps.
- ``runner``: Run maintenance tasks over notes and produce a :class:`ChangePlan` — a PURE,
  read-only step.
- ``settings_merge``: What a settings save writes back into ``[note_maintenance]``.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.editing.note_maintenance.planning.diff import DiffRow, NoteDiff
from omnia.plugins.editing.note_maintenance.planning.note_types import (
    NoteTypePlanner,
    NoteTypeScope,
)
from omnia.plugins.editing.note_maintenance.planning.preview import (
    NotePreview,
    PreviewModel,
)
from omnia.plugins.editing.note_maintenance.planning.runner import (
    ChangePlan,
    FieldChange,
    MaintenanceRunner,
    NoteChange,
    SkippedNotes,
    SkipReason,
    in_run_order,
)
from omnia.plugins.editing.note_maintenance.planning.settings_merge import (
    NoteTypeSectionMerge,
    OptionRow,
    SectionMerge,
    TaskOptions,
    TaskSectionMerge,
)

__all__ = [
    "ChangePlan",
    "DiffRow",
    "FieldChange",
    "MaintenanceRunner",
    "NoteChange",
    "NoteDiff",
    "NotePreview",
    "NoteTypePlanner",
    "NoteTypeScope",
    "NoteTypeSectionMerge",
    "OptionRow",
    "PreviewModel",
    "SectionMerge",
    "SkipReason",
    "SkippedNotes",
    "TaskOptions",
    "TaskSectionMerge",
    "in_run_order",
]
