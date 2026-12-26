"""Small per-note helpers shared by Smart Notes' background writers.

Three writers can touch the note a reviewer is looking at — the clipper regeneration
(:mod:`..regen`), review-time pre-generation (:mod:`..review`) and the review-edit refresh
(:mod:`..edit_refresh`). They read a note the same way, and the last two must not generate the
same note at once, so the reading and the per-note lock live here once.

Every path that writes a run back — the batch, the editor button, review pre-generation and the
regeneration service — puts the results AND the run's generation status onto the note through
:class:`GeneratedNoteWriter`, so none of them can forget the status again.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    GenerationStatus,
    StatusRecorder,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    to_store,
)
from omnia.plugins.intelligence.smart_notes.generation.records.replaced_media import (
    ReplacedMedia,
)

logger = get_logger("smart_notes")


def note_type_name(note: Any) -> str:
    """Return the note's note-type name across Anki versions (``note_type`` / ``model``)."""
    for attr in ("note_type", "model"):
        getter = getattr(note, attr, None)
        if callable(getter):
            data = getter()
            if isinstance(data, dict):
                return str(data.get("name", ""))
    return ""


def note_fields(note: Any) -> dict[str, str]:
    """The note's fields as a plain ``{name: value}`` dict, copied off the live note.

    A copy, so a later write to the note cannot change what was read — the snapshot a diff or a
    background generation works from must stay the value it was when it was taken.
    """
    return {name: str(note[name]) for name in note.keys()}  # noqa: SIM118


class NoteLocks:
    """Note ids being generated right now, shared by the review-time writers.

    Review pre-generation and the review-edit refresh both write the note on screen in the
    background. Two runs on one note would each re-read it, generate, and write — and the later
    write silently discards the earlier one. One lock per note id, held for the length of a run,
    makes the second writer wait (or skip) instead. Main thread only, like every caller.
    """

    def __init__(self) -> None:
        """Start with no note held."""
        self._held: set[int] = set()

    def try_acquire(self, note_id: int) -> bool:
        """Hold ``note_id`` and return True, or return False when it is already held."""
        if note_id in self._held:
            return False
        self._held.add(note_id)
        return True

    def release(self, note_id: int) -> None:
        """Let go of ``note_id`` (safe when it is not held)."""
        self._held.discard(note_id)

    def __contains__(self, note_id: object) -> bool:
        """Whether ``note_id`` is held right now."""
        return note_id in self._held


@dataclass
class AppliedRun:
    """What :meth:`GeneratedNoteWriter.apply` changed on the note (in memory)."""

    #: ``{field: text}`` for every field written; the text is the materialized value WITHOUT
    #: Omnia's provenance mark — what a human is shown.
    written: dict[str, str] = field(default_factory=dict)
    #: Targets left alone because they changed under the run (compare-and-set).
    kept: set[str] = field(default_factory=set)
    #: Media files the written fields STOPPED referencing, to trash once the write has landed.
    superseded: list[str] = field(default_factory=list)
    #: Whether recording the generation status changed the note (tags or status field).
    marked: bool = False


class GeneratedNoteWriter:
    """Puts one run's generated results and its generation status onto a note, in memory.

    The caller persists the note (or not) — one update for content and status together, which
    is what keeps a run at one write per note.

    Args:
        recorder: Records the run's :class:`GenerationStatus` (tags, opt-in status field).
    """

    def __init__(self, recorder: StatusRecorder) -> None:
        self._recorder = recorder

    @property
    def recorder(self) -> StatusRecorder:
        """The status recorder, for callers deciding whether a status-only write is due."""
        return self._recorder

    def apply(
        self,
        note: Any,
        nid: int,
        results: Sequence[tuple[Any, Any]],
        materialize: Callable[[Any, Any], str],
        status: GenerationStatus,
        *,
        attempted: bool = True,
        unchanged_since: Optional[Mapping[str, str]] = None,
        isolate_fields: bool = True,
    ) -> AppliedRun:
        """Write ``results`` into ``note``, then record ``status`` on it.

        Args:
            note: The note, freshly read.
            nid: Its id (for the log; a new note in the Add window is still 0).
            results: ``(rule, GenerationResult)`` pairs; a rule whose target the note lacks is
                skipped.
            materialize: Turns a result into the field's text (media written once).
            status: The run's verdict.
            attempted: Whether the run had work for this note (a skipped note keeps its field).
            unchanged_since: The values the run started from; a target that differs now was
                edited meanwhile and is KEPT (compare-and-set). ``None`` writes unconditionally.
            isolate_fields: Log and skip a field that cannot be written (the interactive
                paths), or let it raise and fail the whole note (the batch, which counts it).
        """
        applied = AppliedRun()
        for rule, result in results:
            name = rule.target_field
            if name not in note:
                continue
            if unchanged_since is not None and note[name] != unchanged_since.get(
                name, note[name]
            ):
                applied.kept.add(name)
                continue
            try:
                before = note[name]
                text = materialize(rule, result)
                value = to_store(text, getattr(result, "kind", "text"))
            except Exception:
                if not isolate_fields:
                    raise
                logger.exception(
                    "smart_notes: could not write field %s of note %s", name, nid
                )
                continue
            note[name] = value
            # Only what the field STOPPED referencing: an identical regeneration can hand back
            # the same filename, which is then both the new reference and an old one.
            applied.superseded.extend(ReplacedMedia.between(before, value))
            applied.written[name] = text
        try:
            applied.marked = self._recorder.apply(
                note, nid, status, attempted=attempted
            )
        except Exception:  # bookkeeping must never cost the generated fields
            logger.exception(
                "smart_notes: could not record the generation status of note %s", nid
            )
        return applied
