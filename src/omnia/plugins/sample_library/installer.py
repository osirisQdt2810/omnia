"""Installing a sample's note type and Smart Notes entry into the open collection.

Two steps, as for every write in Omnia that the user should see coming: :meth:`SampleInstaller.
plan` works out what WOULD change and returns it for the dialog to show, and
:meth:`SampleInstaller.apply` does it inside a ``CollectionOp`` as ONE undo step.

What an install may do to a note type that already exists is the part that matters, so it is
stated once here:

* **never delete a field, a card template or a note.** A field the sample lacks stays; a
  template the sample lacks stays (deleting a template deletes every card made from it);
* **update** adds the fields the note type is missing (at the end, in the sample's order),
  rewrites the front/back of the templates both have, adds the templates it lacks, and replaces
  the CSS — each of which the plan states, the CSS included, since the user's styling is lost.
  The user's own sort field stays. A name that differs from the sample's only in case is
  refused rather than guessed at: Anki treats it as the same name, Smart Notes and Word Mastery
  do not;
* **copy** leaves the existing note type alone and installs a second one beside it, named
  ``<name> (Omnia sample)``.

The collection is passed in (``col``) and only its public ``models`` / config API is used, so a
test drives all of this with a fake.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Any, Optional

from omnia.plugins.sample_library.catalog import Sample
from omnia.plugins.sample_library.note_type import NoteTypeDiff, NoteTypeSpec
from omnia.plugins.sample_library.smart_notes_entry import (
    SMART_NOTES_CONFIG_KEY,
    EntryMergeResult,
    SmartNotesBlobError,
    SmartNotesEntryMerge,
)


class InstallError(RuntimeError):
    """An install cannot go ahead (the message is safe to show the user)."""


class InstallMode(enum.Enum):
    """What an install does about the note type's name."""

    CREATE = "create"  # the name is free: create the note type
    UPDATE = "update"  # the name is taken: update that note type in place
    COPY = "copy"  # the name is taken: install a second note type beside it


@dataclass(frozen=True)
class InstallPlan:
    """What installing a sample would do, worked out before anything is written.

    Attributes:
        note_count: How many notes the target note type has (an update only) — what a new
            card type or a new field will touch.
    """

    sample_id: str
    mode: InstallMode
    target_name: str
    diff: NoteTypeDiff
    smart_notes: Optional[EntryMergeResult]
    note_count: int = 0

    @property
    def confirm_by_default(self) -> bool:
        """Whether the confirmation may default to Yes: not for an update of an existing one."""
        return self.mode is not InstallMode.UPDATE

    def describe(self) -> list[str]:
        """The plan as short lines for the confirmation dialog."""
        if self.mode is InstallMode.UPDATE:
            lines = [
                f"Update the note type “{self.target_name}”:",
                *self._update_lines(),
            ]
        else:
            lines = [f"Create the note type “{self.target_name}”."]
        lines.extend(self._smart_notes_lines())
        if self.mode is InstallMode.UPDATE and self.diff.changes_schema:
            lines.append(
                "Adding fields or card types changes the note type's structure, so the "
                "next AnkiWeb sync will be a one-way (full) sync."
            )
        return lines

    def _update_lines(self) -> list[str]:
        d, notes = self.diff, self.note_count
        lines = []
        if d.templates_to_update:
            lines.append(
                "• rewrite the card templates " + ", ".join(d.templates_to_update)
            )
        if d.css_changes:
            lines.append(
                "• replace the note type's styling (CSS); your current styling is not kept"
            )
        if d.templates_to_add:
            lines.append(
                "• add the card types "
                + ", ".join(d.templates_to_add)
                + (
                    f" — this creates new cards for your {notes} existing notes"
                    if notes
                    else ""
                )
            )
        if d.fields_to_add:
            lines.append(f"• add {len(d.fields_to_add)} missing field(s)")
        if d.blank_fields and notes:
            lines.append(
                f"• your {notes} existing notes have these new fields empty, so their cards "
                "show a gap there until Smart Notes fills them: "
                + ", ".join(d.blank_fields)
            )
        if d.templates_kept:
            lines.append("• keep your own card types " + ", ".join(d.templates_kept))
        lines.append("• no field, card or note is deleted")
        return lines

    def _smart_notes_lines(self) -> list[str]:
        merge = self.smart_notes
        if merge is None:
            return []
        if merge.created_entry:
            return [f"Add its Smart Notes setup ({len(merge.added_rows)} field rules)."]
        parts = []
        if merge.replaced_rows:
            parts.append(
                f"replace {len(merge.replaced_rows)} field rule(s), keeping your "
                "provider, model and voice choices"
            )
        if merge.added_rows:
            parts.append(f"add {len(merge.added_rows)} missing field rule(s)")
        if not parts:
            return ["Its Smart Notes setup is already complete; it is left as it is."]
        return ["Smart Notes: " + " and ".join(parts) + "; other rules are kept."]


class SampleInstaller:
    """Plans and applies ONE sample's note type + Smart Notes entry against a collection."""

    COPY_SUFFIX = " (Omnia sample)"

    def __init__(self, sample: Sample) -> None:
        if sample.note_type is None:
            raise InstallError(f"“{sample.title}” has nothing to install yet.")
        self._sample = sample
        self._spec: NoteTypeSpec = sample.note_type

    def modes(self, col: Any) -> tuple[InstallMode, ...]:
        """The modes open right now: create when the name is free, else update or copy."""
        if col.models.by_name(self._spec.name) is None:
            return (InstallMode.CREATE,)
        return (InstallMode.UPDATE, InstallMode.COPY)

    def plan(
        self, col: Any, mode: InstallMode, *, target_name: str = ""
    ) -> InstallPlan:
        """Work out what installing in ``mode`` would do, without doing any of it.

        Args:
            col: The open collection (read only here).
            mode: The chosen :class:`InstallMode`.
            target_name: For an update, the note type to update when it is not the sample's
                own name (a copy installed earlier). Ignored otherwise.

        Raises:
            InstallError: The mode does not fit the collection, or Smart Notes' stored
                settings cannot be merged into.
        """
        model = None
        if mode is InstallMode.COPY:
            target = self._free_copy_name(col)
        else:
            target = target_name or self._spec.name
            model = col.models.by_name(target)
        self._check(mode, target, model)
        return InstallPlan(
            sample_id=self._sample.id,
            mode=mode,
            target_name=target,
            diff=NoteTypeDiff.between(model, self._spec) if model else NoteTypeDiff(),
            smart_notes=self._merge_smart_notes(col, target),
            note_count=int(col.models.use_count(model)) if model else 0,
        )

    def _check(self, mode: InstallMode, target: str, model: Any) -> None:
        """Refuse a mode that does not fit the collection as it is now.

        Raises:
            InstallError: Create/copy over a taken name, update of a missing note type, or an
                update over names that differ from the sample's only in case.
        """
        if mode is not InstallMode.UPDATE and model is not None:
            raise InstallError(
                f"A note type called “{target}” already exists. Update it or install a "
                "copy instead."
            )
        if mode is InstallMode.UPDATE and model is None:
            raise InstallError(f"There is no note type called “{target}” to update.")
        mismatches = (
            NoteTypeDiff.between(model, self._spec).case_mismatches if model else ()
        )
        if mismatches:
            pairs = ", ".join(
                f"“{theirs}” (the sample says “{ours}”)" for theirs, ours in mismatches
            )
            raise InstallError(
                f"“{target}” spells some names differently from the sample: {pairs}. Smart "
                "Notes and Memory Stages match names exactly, so an update would set up "
                "fields that are not there. Rename them in Tools → Manage Note Types, or "
                "install a copy instead."
            )

    def apply(self, col: Any, plan: InstallPlan) -> Any:
        """Carry out ``plan`` as one undo step; the body of a ``CollectionOp``.

        The collection is re-read here rather than trusting the plan's snapshot, which the user
        may have looked at for a while: an update applies to the note type as it is NOW, and a
        create refuses a name that was taken in the meantime.

        Every check runs before the undo entry is opened, so a refusal leaves nothing behind.
        If Anki itself fails half-way, what this step already changed is rolled back with it,
        so a failure leaves neither a half-installed note type nor an empty undo step.

        Returns:
            The ``OpChanges`` of the merged undo entry.

        Raises:
            InstallError: The collection changed so that the plan no longer applies.
        """
        model = col.models.by_name(plan.target_name)
        self._check(plan.mode, plan.target_name, model)
        merge = self._merge_smart_notes(col, plan.target_name)

        undo = col.add_custom_undo_entry(f"Install sample: {self._sample.title}")
        try:
            if model is not None:
                self._update(col, model)
            else:
                self._create(col, plan.target_name)
            if merge is not None and merge.blob != col.get_config(
                SMART_NOTES_CONFIG_KEY, None
            ):
                col.set_config(SMART_NOTES_CONFIG_KEY, merge.blob, undoable=True)
        except Exception:
            # Re-raised: the CollectionOp reports it. Merging first makes the one undo below
            # take back everything this step did, however far it got.
            col.merge_undo_entries(undo)
            col.undo()
            raise
        return col.merge_undo_entries(undo)

    # --- note type ---------------------------------------------------------------------
    def _create(self, col: Any, name: str) -> None:
        """Build the note type through Anki's own constructors and add it.

        Built rather than copied from a stored dict so every id, ordinal and sync stamp is
        minted fresh by this collection.
        """
        models = col.models
        model = models.new(name)
        for field_name in self._spec.fields:
            models.add_field(model, models.new_field(field_name))
        for spec in self._spec.templates:
            template = models.new_template(spec.name)
            template["qfmt"] = spec.front
            template["afmt"] = spec.back
            models.add_template(model, template)
        model["css"] = self._spec.css
        models.set_sort_index(model, self._spec.sort_index)
        models.add_dict(model)

    def _update(self, col: Any, model: dict[str, Any]) -> None:
        """Bring ``model`` up to the sample without removing anything from it."""
        models = col.models
        diff = NoteTypeDiff.between(model, self._spec)
        for field_name in diff.fields_to_add:
            models.add_field(model, models.new_field(field_name))
        for spec in self._spec.templates:
            # Exact names: a case-only difference was refused by ``_check``.
            current = next((t for t in model["tmpls"] if t["name"] == spec.name), None)
            if current is None:
                current = models.new_template(spec.name)
                current["qfmt"], current["afmt"] = spec.front, spec.back
                models.add_template(model, current)
            else:
                current["qfmt"], current["afmt"] = spec.front, spec.back
        model["css"] = self._spec.css
        models.update_dict(model)

    def _free_copy_name(self, col: Any) -> str:
        """``<name> (Omnia sample)``, numbered when even that is taken."""
        base = f"{self._spec.name}{self.COPY_SUFFIX}"
        name, number = base, 2
        while col.models.by_name(name) is not None:
            name = f"{self._spec.name} (Omnia sample {number})"
            number += 1
        return name

    # --- Smart Notes -------------------------------------------------------------------
    def _merge_smart_notes(self, col: Any, target: str) -> Optional[EntryMergeResult]:
        entry = self._sample.smart_notes_entry
        if entry is None:
            return None
        try:
            return SmartNotesEntryMerge(entry).merge(
                col.get_config(SMART_NOTES_CONFIG_KEY, None), target
            )
        except SmartNotesBlobError as exc:
            raise InstallError(
                f"Smart Notes' saved settings could not be read ({exc}); nothing was changed."
            ) from exc
