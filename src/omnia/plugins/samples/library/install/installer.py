"""Installing a sample's note type and Smart Notes entry into the open collection.

Two steps, as for every write in Omnia that the user should see coming: :meth:`SampleInstaller.
plan` works out what WOULD change and returns it for the dialog to show, and
:meth:`SampleInstaller.apply` does it inside a ``CollectionOp`` as ONE undo step.

What an install may do to a note type that already exists is the part that matters, so it is
stated once here:

* **never delete a card template or a note, and never a field the user could still want.** A
  field the sample lacks stays; a template the sample lacks stays (deleting a template deletes
  every card made from it). The one field an update removes is one the sample REPLACED: a
  later version renamed field A to B (the manifest's ``field_renames``), so A is renamed to B
  with its content, and a B the note type already had is removed first; or a later version
  dropped field C (``field_removals``). A field that goes away first hands its content to its
  successor on every note where that one is empty (:mod:`~.retired_fields`), and the plan
  names every rename and removal. An ``html5_audio`` removal (ADR-102) retires a filename
  field after its audio field became an ``<audio>`` element on every note; the dialog asks for
  a backup first;
* **update** adds the fields the note type is missing (at the end, in the sample's order),
  rewrites the front/back of the templates both have, adds the templates it lacks, and replaces
  the CSS — each of which the plan states, the CSS included, since the user's styling is lost.
  The user's own sort field stays. A name that differs from the sample's only in case is
  refused rather than guessed at: Anki treats it as the same name, Smart Notes and Memory Stages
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

from omnia.core.language.i18n import Text, join, t
from omnia.core.system import anki_compat
from omnia.plugins.samples.library.catalog import Sample
from omnia.plugins.samples.library.install.note_type import (
    NoteTypeDiff,
    NoteTypeSpec,
)
from omnia.plugins.samples.library.install.retired_fields import AudioCarry
from omnia.plugins.samples.library.install.smart_notes_entry import (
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

    @property
    def needs_backup(self) -> bool:
        """Whether the dialog takes a backup first: an update that removes fields (ADR-102).

        A removed field's content is gone for good once the note type is saved, and the one
        undo step does not survive closing Anki; a backup does.
        """
        return self.mode is InstallMode.UPDATE and bool(self.diff.fields_to_remove)

    def describe(self) -> list[str]:
        """The plan as short lines for the confirmation dialog, in Omnia's language."""
        if self.mode is InstallMode.UPDATE:
            lines = [
                t(
                    "Update the note type “{name}”:",
                    "Cập nhật note type “{name}”:",
                    name=self.target_name,
                ),
                *self._update_lines(),
            ]
        else:
            lines = [
                t(
                    "Create the note type “{name}”.",
                    "Tạo note type “{name}”.",
                    name=self.target_name,
                )
            ]
        lines.extend(self._smart_notes_lines())
        if self.mode is InstallMode.UPDATE and self.diff.changes_schema:
            lines.append(
                t(
                    "Adding fields or card types changes the note type's structure, so the "
                    "next AnkiWeb sync will be a one-way (full) sync.",
                    "Thêm field hoặc loại thẻ sẽ đổi cấu trúc của note type, nên lần đồng bộ "
                    "AnkiWeb tới sẽ là đồng bộ một chiều (toàn bộ).",
                )
                if not (self.diff.fields_to_rename or self.diff.fields_to_remove)
                else t(
                    "Renaming or removing fields changes the note type's structure, so the "
                    "next AnkiWeb sync will be a one-way (full) sync: choose Upload on this "
                    "computer.",
                    "Đổi tên hoặc xóa field sẽ đổi cấu trúc của note type, nên lần đồng bộ "
                    "AnkiWeb tới sẽ là đồng bộ một chiều (toàn bộ): hãy chọn Upload trên máy "
                    "này.",
                )
            )
        return lines

    def _update_lines(self) -> list[str]:
        d, notes = self.diff, self.note_count
        lines = self._retired_lines()
        if d.templates_to_update:
            lines.append(
                t(
                    "• rewrite the card templates {names}",
                    "• viết lại các card template {names}",
                    names=", ".join(d.templates_to_update),
                )
            )
        if d.css_changes:
            lines.append(
                t(
                    "• replace the note type's styling (CSS); your current styling is not "
                    "kept",
                    "• thay giao diện (CSS) của note type; giao diện hiện tại của bạn không "
                    "được giữ",
                )
            )
        if d.templates_waiting:
            lines.append(
                t(
                    "• add the card types {names} — your {notes} existing notes get no "
                    "new card: these need the new fields",
                    "• thêm các loại thẻ {names} — {notes} note hiện có của bạn không có "
                    "thêm thẻ nào: các thẻ này cần những field mới",
                    names=", ".join(d.templates_waiting),
                    notes=notes,
                )
                if notes
                else t(
                    "• add the card types {names}",
                    "• thêm các loại thẻ {names}",
                    names=", ".join(d.templates_waiting),
                )
            )
        making = [n for n in d.templates_to_add if n not in d.templates_waiting]
        if making:
            names = ", ".join(making)
            lines.append(
                t(
                    "• add the card types {names} — this creates new cards for your "
                    "{notes} existing notes",
                    "• thêm các loại thẻ {names} — việc này tạo thẻ mới cho {notes} note "
                    "hiện có của bạn",
                    names=names,
                    notes=notes,
                )
                if notes
                else t(
                    "• add the card types {names}",
                    "• thêm các loại thẻ {names}",
                    names=names,
                )
            )
        if d.fields_to_add:
            lines.append(
                t(
                    "• add {count} missing field(s)",
                    "• thêm {count} field còn thiếu",
                    count=len(d.fields_to_add),
                )
            )
        if d.blank_fields and notes:
            lines.append(
                t(
                    "• your {notes} existing notes have these new fields empty, so their "
                    "cards show a gap there until Smart Notes fills them: {names}",
                    "• {notes} note hiện có của bạn sẽ để trống các field mới này, nên thẻ "
                    "của chúng có chỗ trống ở đó cho tới khi Smart Notes điền vào: {names}",
                    notes=notes,
                    names=", ".join(d.blank_fields),
                )
            )
        if d.templates_kept:
            lines.append(
                t(
                    "• keep your own card types {names}",
                    "• giữ các loại thẻ riêng của bạn: {names}",
                    names=", ".join(d.templates_kept),
                )
            )
        lines.append(
            t(
                "• no card or note is deleted",
                "• không thẻ hay note nào bị xóa",
            )
            if d.fields_to_remove
            else t(
                "• no field, card or note is deleted",
                "• không field, thẻ hay note nào bị xóa",
            )
        )
        return lines

    def _retired_lines(self) -> list[str]:
        """The renamed and removed fields, each with what happens to its content."""
        d = self.diff
        carried = {c.source: c.target for c in d.fields_to_carry}
        replaced = {carried[f] for f in d.fields_to_remove if f in carried}
        audio = [c for c in d.fields_to_carry if isinstance(c, AudioCarry)]
        lines = []
        if audio:
            lines.append(
                t(
                    "• make {count} audio fields play in every Anki app (their sound "
                    "becomes an HTML5 player the cards start themselves), then remove the "
                    "{count} filename fields they no longer need: {names}",
                    "• cho {count} field audio phát được trên mọi ứng dụng Anki (âm thanh "
                    "thành trình phát HTML5 do thẻ tự chạy), rồi xóa {count} field tên tệp "
                    "không còn cần: {names}",
                    count=len(audio),
                    names=", ".join(c.source for c in audio),
                )
            )
        for rename in d.fields_to_rename:
            lines.append(
                t(
                    "• rename the field “{old}” to “{new}”, keeping its content; the "
                    "current “{new}” field is deleted, and a note whose “{old}” is empty "
                    "keeps its “{new}” content",
                    "• đổi tên field “{old}” thành “{new}”, giữ nội dung; field “{new}” "
                    "hiện có bị xóa, và note nào có “{old}” rỗng thì giữ nội dung “{new}” "
                    "của nó",
                    old=rename.old,
                    new=rename.new,
                )
                if rename.old in replaced
                else t(
                    "• rename the field “{old}” to “{new}”, keeping its content",
                    "• đổi tên field “{old}” thành “{new}”, giữ nội dung",
                    old=rename.old,
                    new=rename.new,
                )
            )
        renamed = {r.old for r in d.fields_to_rename}
        converted = {c.source for c in audio}
        for field_name in d.fields_to_remove:
            into = carried.get(field_name)
            if into in renamed or field_name in converted:
                continue  # said with its rename / the audio line above
            lines.append(
                t(
                    "• remove the field “{name}”; a note whose “{into}” is empty or shows "
                    "the same text takes its content first",
                    "• xóa field “{name}”; note nào có “{into}” rỗng hoặc cùng nội dung thì "
                    "nhận nội dung của nó trước",
                    name=field_name,
                    into=into,
                )
                if into
                else t(
                    "• remove the field “{name}” and its content: the sample no longer "
                    "uses it",
                    "• xóa field “{name}” cùng nội dung: mẫu không còn dùng nó",
                    name=field_name,
                )
            )
        return lines

    def _smart_notes_lines(self) -> list[str]:
        merge = self.smart_notes
        if merge is None:
            return []
        if merge.created_entry:
            return [
                t(
                    "Add its Smart Notes setup ({count} field rules).",
                    "Thêm thiết lập Smart Notes của mẫu ({count} quy tắc field).",
                    count=len(merge.added_rows),
                )
            ]
        replaced, added = len(merge.replaced_rows), len(merge.added_rows)
        lines = self._replace_lines(replaced, added)
        if merge.removed_rows:
            lines.append(
                t(
                    "Smart Notes: remove the rules of the renamed fields {names}.",
                    "Smart Notes: xóa quy tắc của các field đã đổi tên {names}.",
                    names=", ".join(merge.removed_rows),
                )
            )
        return lines

    @staticmethod
    def _replace_lines(replaced: int, added: int) -> list[str]:
        if replaced and added:
            return [
                t(
                    "Smart Notes: replace {replaced} field rule(s), keeping your provider, "
                    "model and voice choices and add {added} missing field rule(s); other "
                    "rules are kept.",
                    "Smart Notes: thay {replaced} quy tắc field, giữ lựa chọn nhà cung cấp, "
                    "model và giọng đọc của bạn, và thêm {added} quy tắc field còn thiếu; các "
                    "quy tắc khác được giữ.",
                    replaced=replaced,
                    added=added,
                )
            ]
        if replaced:
            return [
                t(
                    "Smart Notes: replace {replaced} field rule(s), keeping your provider, "
                    "model and voice choices; other rules are kept.",
                    "Smart Notes: thay {replaced} quy tắc field, giữ lựa chọn nhà cung cấp, "
                    "model và giọng đọc của bạn; các quy tắc khác được giữ.",
                    replaced=replaced,
                )
            ]
        if added:
            return [
                t(
                    "Smart Notes: add {added} missing field rule(s); other rules are kept.",
                    "Smart Notes: thêm {added} quy tắc field còn thiếu; các quy tắc khác "
                    "được giữ.",
                    added=added,
                )
            ]
        return [
            t(
                "Its Smart Notes setup is already complete; it is left as it is.",
                "Thiết lập Smart Notes của mẫu đã đầy đủ; được để nguyên.",
            )
        ]


class SampleInstaller:
    """Plans and applies ONE sample's note type + Smart Notes entry against a collection."""

    COPY_SUFFIX = " (Omnia sample)"

    def __init__(self, sample: Sample) -> None:
        if sample.note_type is None:
            raise InstallError(
                Text(
                    "“{title}” has nothing to install yet.",
                    "“{title}” chưa có gì để cài.",
                ).format(title=sample.title)
            )
        self._sample = sample
        self._spec: NoteTypeSpec = sample.note_type
        self._retired = sample.manifest.retired_fields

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
            diff=self._diff(model) if model else NoteTypeDiff(),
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
                Text(
                    "A note type called “{name}” already exists. Update it or install a "
                    "copy instead.",
                    "Đã có một note type tên “{name}”. Hãy cập nhật nó hoặc cài một bản sao.",
                ).format(name=target)
            )
        if mode is InstallMode.UPDATE and model is None:
            raise InstallError(
                Text(
                    "There is no note type called “{name}” to update.",
                    "Không có note type nào tên “{name}” để cập nhật.",
                ).format(name=target)
            )
        mismatches = self._diff(model).case_mismatches if model else ()
        if mismatches:
            pairs = join(
                ", ",
                (
                    Text(
                        "“{theirs}” (the sample says “{ours}”)",
                        "“{theirs}” (mẫu ghi “{ours}”)",
                    ).format(theirs=theirs, ours=ours)
                    for theirs, ours in mismatches
                ),
            )
            raise InstallError(
                Text(
                    "“{name}” spells some names differently from the sample: {pairs}. Smart "
                    "Notes and Memory Stages match names exactly, so an update would set up "
                    "fields that are not there. Rename them in Tools → Manage Note Types, or "
                    "install a copy instead.",
                    "“{name}” viết một số tên khác với mẫu: {pairs}. Smart Notes và Memory "
                    "Stages khớp tên chính xác, nên cập nhật sẽ thiết lập những field không "
                    "có ở đó. Hãy đổi tên chúng ở Tools → Manage Note Types, hoặc cài một "
                    "bản sao.",
                ).format(name=target, pairs=pairs)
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

        undo = col.add_custom_undo_entry(
            t("Install sample: {title}", "Cài mẫu: {title}", title=self._sample.title)
        )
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
        return anki_compat.merge_into_step(col, undo)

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
        """Bring ``model`` up to the sample, removing only the fields a rename replaces."""
        models = col.models
        diff = self._diff(model)
        # Content first, then remove, then rename: a field cannot take the name of one still
        # there, and a removed field's content is gone.
        self._carry_content(col, model, diff)
        for field_name in diff.fields_to_remove:
            models.remove_field(model, _field(model, field_name))
        for rename in diff.fields_to_rename:
            models.rename_field(model, _field(model, rename.old), rename.new)
        for field_name in diff.fields_to_add:
            models.add_field(model, models.new_field(field_name))
        if diff.fields_to_remove or diff.fields_to_rename or diff.fields_to_add:
            # Saved before the templates are written: on save Anki strips every reference to a
            # removed field from the templates (and renames those to a renamed one). The new
            # templates use a removed field's name for its successor ({{Synonyms}} once the
            # explained list takes that name), so written first they would lose it.
            models.update_dict(model)
            model = models.by_name(model["name"])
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

    @staticmethod
    def _carry_content(col: Any, model: dict[str, Any], diff: NoteTypeDiff) -> None:
        """Hand each leaving field's content to its successor on the notes that need it.

        Written with ``col.update_notes``, inside the install's undo step (``apply`` merges it).
        """
        carries = diff.fields_to_carry
        if not carries:
            return
        notes = []
        for nid in col.models.nids(model["id"]):
            note = col.get_note(nid)
            changed = False
            for carry in carries:
                value = carry.carried(note[carry.target], note[carry.source])
                if value is not None:
                    note[carry.target] = value
                    changed = True
            if changed:
                notes.append(note)
        if notes:
            col.update_notes(notes)

    def _diff(self, model: dict[str, Any]) -> NoteTypeDiff:
        return NoteTypeDiff.between(model, self._spec, self._retired)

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
                col.get_config(SMART_NOTES_CONFIG_KEY, None),
                target,
                retired=self._retired.names(),
            )
        except SmartNotesBlobError as exc:
            raise InstallError(
                Text(
                    "Smart Notes' saved settings could not be read ({error}); nothing was "
                    "changed.",
                    "Không đọc được cài đặt đã lưu của Smart Notes ({error}); chưa có gì bị "
                    "thay đổi.",
                ).format(error=exc)
            ) from exc


def _field(model: dict[str, Any], name: str) -> dict[str, Any]:
    """The field dict of ``model`` named ``name`` (exactly as the diff spelled it)."""
    return next(f for f in model["flds"] if f["name"] == name)
