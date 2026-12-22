"""How a note's last generation run ended, recorded ON the note so it can be found later.

A batch reports its outcome once, in a tooltip, and the tooltip is gone in seconds. A clipped
word whose Image errored or whose Definition was blocked then looks like every other note in the
deck, and nothing leads the user back to it. So each note a run touched carries its verdict:

* **tags**, always: ``omnia::gen::failed`` when a field's tool chain BROKE, and
  ``omnia::gen::blocked`` when a field was held back for a missing prerequisite. A run that
  judged the whole note and left neither removes them, so ``tag:omnia::gen::*`` in the Browser
  is exactly the unfinished notes. A chain where every tool merely declined ("unproductive" — a
  cloze whose word is not in the sentence) is NOT a failure: nothing is wrong and a retry would
  decline again, so tagging it would only bury the real failures in noise.
* **a status field**, only when the user opted in (``gen_status_field``) AND the note type has
  the :data:`STATUS_FIELD` field: a one-line plain-text verdict with a timestamp. Adding the field
  is a schema change (a one-way full sync), so it is never created here — only by the settings
  dialog, after the user confirms. It is Omnia's bookkeeping, never generation material: it is
  not a target (``generatable_fields``), not an input (:func:`smart_field_names`, and the prompt
  renderer reads it as empty) and not a review edit (``FieldEdit.between``).

Pure: no ``aqt``/``anki`` import. A note is anything with a ``tags`` list, ``keys()`` and
dict-style field access, so the Anki ``Note`` and the tests' fakes both fit.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesNoteTypeConfig,
        SmartNotesSettings,
    )

logger = get_logger("smart_notes")

FAILED_TAG = "omnia::gen::failed"
BLOCKED_TAG = "omnia::gen::blocked"
#: The opt-in status field. Never a generation target or input (see :func:`is_status_field`).
STATUS_FIELD = "Omnia (gen status)"


def is_status_field(name: str) -> bool:
    """Whether ``name`` is the status field (case-insensitive, like Anki's field names)."""
    return name.strip().lower() == STATUS_FIELD.lower()


def smart_field_names(names: Iterable[str]) -> list[str]:
    """``names`` without the status field: the fields Smart Notes may read, offer or target.

    Every place that lists a note type's fields for generation — the table, the dependency
    graph, the prompt-authoring helpers, a whole-note regeneration — goes through this, so the
    bookkeeping field cannot leak into one of them as an input.
    """
    return [name for name in names if not is_status_field(name)]


def status_field_name(note: Any) -> Optional[str]:
    """The note's own spelling of the status field, or ``None`` when it has none."""
    for name in note.keys():  # noqa: SIM118 — an Anki Note is not iterable by key
        if is_status_field(name):
            return str(name)
    return None


def judges_whole_note(
    config: SmartNotesNoteTypeConfig,
    attempted: Iterable[str],
    fields: Mapping[str, str],
) -> bool:
    """Whether a run that attempted ``attempted`` said something about EVERY field that matters.

    A field the run did not attempt can still be failed or blocked from an earlier run only if
    it is EMPTY — a failed or blocked field is never written. So the run judged the whole note
    when every generatable field was either attempted or already holds content (``fields`` is
    the note as the run read it). That is what lets "regenerate the field that failed" clear
    the tag, while a Definition-only run leaves an empty, failed Image tagged.

    A row the note is not meant for (its ``applies_when`` field is empty) is judged too: it is
    empty by design, never failed or blocked, so a run that left it alone still knows all there
    is to know — and the next run clears a ``blocked`` an older build put there for it.
    """
    tried = {name.strip().lower() for name in attempted}
    return all(
        row.field.strip().lower() in tried
        or str(fields.get(row.field, "")).strip()
        or not row.applies_to(fields)
        for row in config.generatable_fields()
    )


@dataclass(frozen=True)
class GenerationStatus:
    """The verdict of one note's run: which fields broke, which were blocked.

    ``broken`` is a whole-note failure (planning, a gate, the commit or the run itself raised),
    where nothing is known about the individual fields — so it sets the failed tag and leaves
    the blocked tag exactly as it was rather than guessing.

    ``complete`` says the run judged the whole note (:func:`judges_whole_note`). A PARTIAL run
    may only add tags, never clear them — it knows nothing about the fields it did not try —
    and its status-field line says ``partial:``.
    """

    failed_fields: tuple[str, ...] = ()
    blocked_fields: tuple[str, ...] = ()
    broken: bool = False
    complete: bool = True

    @classmethod
    def of(
        cls, blocked: Iterable[Any], failed: Iterable[Any], *, complete: bool = True
    ) -> GenerationStatus:
        """Build the verdict from the engine's ``BlockedField`` / ``FailedField`` lists.

        The ONE definition of a failed field: ``kind == "error"``. An "unproductive" chain
        declined, it did not break (see the module docstring).
        """
        return cls(
            failed_fields=tuple(item.field for item in failed if item.kind == "error"),
            blocked_fields=tuple(item.target_field for item in blocked),
            complete=complete,
        )

    def wanted_tags(self) -> dict[str, Optional[bool]]:
        """Each status tag mapped to on (True), off (False) or leave alone (None)."""
        if self.broken:
            return {FAILED_TAG: True, BLOCKED_TAG: None}
        if not self.complete:
            return {
                FAILED_TAG: True if self.failed_fields else None,
                BLOCKED_TAG: True if self.blocked_fields else None,
            }
        return {
            FAILED_TAG: bool(self.failed_fields),
            BLOCKED_TAG: bool(self.blocked_fields),
        }

    def tags_differ(self, tags: Iterable[str]) -> bool:
        """Whether ``tags`` disagree with this verdict (i.e. a retag would change something)."""
        have = {tag.lower() for tag in tags}
        return any(
            on is not None and on != (tag.lower() in have)
            for tag, on in self.wanted_tags().items()
        )

    def describe(self, when: datetime) -> str:
        """The status field's one-line text, e.g. ``failed: Image; blocked: Definition · <ts>``."""
        stamp = when.strftime("%Y-%m-%d %H:%M")
        if self.broken:
            return f"failed: whole note · {stamp}"
        parts = []
        if self.failed_fields:
            parts.append(f"failed: {', '.join(self.failed_fields)}")
        if self.blocked_fields:
            parts.append(f"blocked: {', '.join(self.blocked_fields)}")
        prefix = "" if self.complete else "partial: "
        return f"{prefix}{'; '.join(parts) or 'ok'} · {stamp}"


@dataclass(frozen=True)
class NoteMarks:
    """What a note carried, as last read, that decides whether recording a verdict writes.

    Read where the note is read anyway (planning, the regeneration snapshot), so a note with
    nothing else to write is only fetched again when its verdict would actually change it.
    """

    tags: tuple[str, ...] = ()
    #: The note's spelling of the status field, or ``None`` when its note type has none.
    status_field: Optional[str] = None

    @classmethod
    def read(cls, note: Any) -> NoteMarks:
        """The marks of ``note`` as it is now."""
        return cls(tuple(getattr(note, "tags", None) or ()), status_field_name(note))


class StatusRecorder:
    """Puts a :class:`GenerationStatus` on a note: the tags always, the field when opted in.

    Only ever mutates the note in memory; the caller writes it, inside the update it was going
    to make anyway, so a run costs at most one write per note and fires no add hook.

    Args:
        record_field: The ``gen_status_field`` option — also write the status field (when the
            note type has it).
        clock: The timestamp source, injected so tests can pin it.
    """

    def __init__(
        self,
        *,
        record_field: bool = False,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._record_field = record_field
        self._clock = clock

    @classmethod
    def for_settings(cls, settings: SmartNotesSettings) -> StatusRecorder:
        """The recorder the user's options ask for."""
        return cls(record_field=settings.gen_status_field)

    def needs_write(
        self, status: GenerationStatus, marks: NoteMarks, *, attempted: bool
    ) -> bool:
        """Whether a note with nothing else to write must still be read and written.

        ``attempted`` says the run had work for the note: a note it skipped outright keeps its
        status field untouched.
        """
        return status.tags_differ(marks.tags) or (
            self._record_field and attempted and marks.status_field is not None
        )

    def apply(
        self, note: Any, nid: int, status: GenerationStatus, *, attempted: bool
    ) -> bool:
        """Retag ``note`` (and fill its status field) in memory; return whether it changed."""
        retagged = _retag(note, status)
        changed = retagged
        if self._record_field and (attempted or retagged):
            name = status_field_name(note)
            if name is not None:
                note[name] = status.describe(self._clock())
                changed = True
            else:
                logger.debug(
                    "smart_notes: note %s has no %r field; status not recorded",
                    nid,
                    STATUS_FIELD,
                )
        if retagged:
            logger.info(
                "smart_notes: note %s generation status — failed: %s; blocked: %s",
                nid,
                "whole note" if status.broken else list(status.failed_fields),
                list(status.blocked_fields),
            )
        return changed


def _retag(note: Any, status: GenerationStatus) -> bool:
    """Set/clear the status tags on ``note.tags``; return whether the list changed.

    Edits the list directly rather than through ``Note.add_tag``/``has_tag``, which need the
    collection; Anki tags are case-insensitive, so the comparison is too.
    """
    tags = list(getattr(note, "tags", None) or [])
    kept = list(tags)
    for tag, on in status.wanted_tags().items():
        present = any(existing.lower() == tag.lower() for existing in kept)
        if on and not present:
            kept.append(tag)
        elif on is False and present:
            kept = [existing for existing in kept if existing.lower() != tag.lower()]
    if kept == tags:
        return False
    note.tags = kept
    return True


def note_types_needing_status_field(
    settings: SmartNotesSettings,
    field_names: Callable[[str], list[str]],
    only: Optional[Iterable[str]] = None,
) -> list[str]:
    """The configured note types that exist but lack :data:`STATUS_FIELD`, in config order.

    ``field_names`` returns a note type's fields (``[]`` for one that no longer exists, which is
    then skipped — there is nothing to add the field to). A note type with no smart-notes rows is
    left alone: nothing generates it, so there would be nothing to record. ``only`` narrows the
    question to those note types (the one a save just configured).
    """
    wanted = None if only is None else set(only)
    needing = []
    for config in settings.note_types:
        if not config.fields or (wanted is not None and config.note_type not in wanted):
            continue
        names = field_names(config.note_type)
        if names and not any(is_status_field(name) for name in names):
            needing.append(config.note_type)
    return needing
