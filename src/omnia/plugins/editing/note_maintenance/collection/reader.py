"""Reading the selected notes out of the collection, as the snapshots the tasks work on.

Runs off the main thread inside the scan's background op. Collection access goes through
:mod:`omnia.core.system.anki_compat` (whose Anki imports are lazy), so this module imports headless and
tests point ``anki_compat`` at a fake collection.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.editing.note_maintenance.tasks.contract import NoteView

logger = get_logger("note_maintenance")


def note_views(note_ids: Sequence[int]) -> list[NoteView]:
    """Read ``note_ids`` out of the collection as the immutable snapshots tasks work on.

    Runs off the main thread inside the scan's background op. A note that cannot be read (it
    was deleted between the selection and the scan) is SKIPPED — one missing note must not cost
    the user the whole run.

    Args:
        note_ids: The selected note ids.

    Returns:
        One :class:`NoteView` per readable note, keeping the note type's own field order.
    """
    views: list[NoteView] = []
    for note_id in note_ids:
        note = anki_compat.get_note_or_none(int(note_id))
        if note is None:
            logger.warning("note %s is gone; skipping it", note_id)
            continue
        views.append(
            NoteView(
                note_id=int(note_id),
                note_type=_note_type_name(note),
                # items() preserves the NOTE TYPE's field order — the order the preview shows.
                fields={name: str(value) for name, value in note.items()},
            )
        )
    return views


def _note_type_name(note: Any) -> str:
    """The note's note-type name, or ``""`` when it can't be resolved."""
    model = note.note_type()
    return str((model or {}).get("name", ""))
