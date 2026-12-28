"""Carrying out an :class:`InterviewMergePlan` on a collection: :class:`InterviewMerge`.

Run it on a collection whose Interview Speaking note type is 1.6.0 or later (it needs the Parts
field). Look at :meth:`InterviewMerge.dry_run` first; :meth:`InterviewMerge.apply` then writes
the same plan as ONE undo step: the question notes get their fields, and the old notes are
suspended and tagged ``omnia::merged``. No note is ever deleted.

There is no menu entry: it is a one-off for collections made before 1.6.0, run from Anki's
Debug Console (``mw.col``) or on a collection file with Anki closed.

The collection is passed in and only its public notes, scheduler, tags and undo API is used, so
a test drives this with a fake.
"""

from __future__ import annotations

from typing import Any

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_prep.merge.plan import (
    MERGED_TAG,
    InterviewMergePlan,
    MergeNote,
)

#: The note type the sample installs.
NOTE_TYPE = "Interview Speaking"
_UNDO_NAME = "Merge Interview Speaking notes"


class InterviewMergeError(RuntimeError):
    """The merge cannot run on this collection (the message says why)."""


class InterviewMerge:
    """The merge of one collection's old Interview Speaking notes.

    Args:
        col: The collection (``mw.col``, or one opened from a file).
        note_type: The note type's name, when it was installed under another one.
    """

    def __init__(self, col: Any, note_type: str = NOTE_TYPE) -> None:
        self._col = col
        self._note_type = note_type

    def plan(self) -> InterviewMergePlan:
        """What :meth:`apply` would do, read from the collection now."""
        model = self._col.models.by_name(self._note_type)
        if model is None:
            raise InterviewMergeError(f"no note type named {self._note_type!r}")
        if "Parts" not in {f["name"] for f in model["flds"]}:
            raise InterviewMergeError(
                f"{self._note_type!r} has no Parts field: update the sample first"
            )
        notes = []
        for nid in self._col.models.nids(model["id"]):
            note = self._col.get_note(nid)
            notes.append(MergeNote(int(nid), dict(note.items()), tuple(note.tags)))
        return InterviewMergePlan(notes)

    def dry_run(self) -> str:
        """The plan as text, one line per merge and per skipped note; nothing is written."""
        return "\n".join(self.plan().report())

    def apply(self) -> InterviewMergePlan:
        """Merge, as one undo step, and return the plan that was carried out."""
        plan = self.plan()
        merges = plan.merges()
        if not merges:
            return plan
        col = self._col
        step = col.add_custom_undo_entry(_UNDO_NAME)
        targets = []
        for merge in merges:
            note = col.get_note(merge.target.note_id)
            for name, value in merge.changes.items():
                note[name] = value
            targets.append(note)
        col.update_notes(targets)
        sources = [s.note_id for m in merges for s in m.sources]
        card_ids = [cid for nid in sources for cid in col.card_ids_of_note(nid)]
        col.sched.suspend_cards(card_ids)
        col.tags.bulk_add(sources, MERGED_TAG)
        anki_compat.merge_into_step(col, step)
        return plan
