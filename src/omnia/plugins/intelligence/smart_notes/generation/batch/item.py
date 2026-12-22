"""One note's place in a batch: its plan, its run while live, and its outcome."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.plugins.intelligence.smart_notes.engine import (
    GenerationResult,
    GenerationService,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.materializer import (
    fell_back,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.summary import (
    MAX_EXAMPLES,
    failure_examples,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    GenerationStatus,
    NoteMarks,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldRule,
        SmartNotesNoteTypeConfig,
    )
    from omnia.plugins.intelligence.smart_notes.engine.batching import (
        FieldWork,
    )
    from omnia.plugins.intelligence.smart_notes.engine.note_run import NoteRun

logger = get_logger("smart_notes")


@dataclass
class NotePlan:
    """One note's generation inputs, read on the main thread.

    The background op DOES touch the collection: media results are materialized as they are
    produced, so add_media_file runs inside the QueryOp. That is safe because
    ``anki_compat.add_media_file`` marshals the write onto the MAIN thread and waits — it no
    longer relies on the op body having the collection thread to itself, which stopped being
    true when the op moved to ``without_collection()``. Materializing inside the op is what lets
    a later tool read the reference the note will hold. These inputs are still read on the main
    thread."""

    nid: int
    config: SmartNotesNoteTypeConfig
    fields: dict[str, str]
    # The note's tags + status field as read here, so the write-back can tell whether recording
    # its verdict changes anything without re-reading every note that has nothing else to write.
    marks: NoteMarks = field(default_factory=NoteMarks)
    # Whether the run judges every field of the note (``judges_whole_note``): only then may its
    # verdict clear a status tag. A run narrowed to some fields may only add them.
    whole_note: bool = True


def _unmaterialized(rule: Any, result: GenerationResult) -> str:
    """The fallback for an outcome built without its note's materializer.

    TEXT needs no materializer — no bytes, no media folder, nothing to name — so it is
    rendered here exactly as :func:`materialize` would. The first version of this raised for
    ANY kind, which turned a note whose only result was plain text into a counted failure
    written nowhere: precisely the "no output, no error" shape this whole change set out to
    remove, recreated one layer down.

    Media still raises, because a caller that produced bytes and carried no way to store them
    has a bug that silence would hide.
    """
    if result.kind == "text":
        return result.text or ""
    raise RuntimeError(
        f"no materializer for {getattr(rule, 'target_field', '?')!r}: an outcome carrying a "
        f"{result.kind} result must be built with the note's materializer"
    )


@dataclass
class NoteOutcome:
    """The generated results for one note (or its failure), carried back to the main thread."""

    nid: int
    # The note's own memoised materializer, carried from generation to the write so both see
    # the SAME media filename. Defaults to a fresh one for the outcomes built in tests and on
    # the failure paths, which have no media to write.
    materialize: Callable[[SmartNotesFieldRule, GenerationResult], str] = field(
        default=_unmaterialized
    )
    results: list[tuple[SmartNotesFieldRule, GenerationResult]] = field(
        default_factory=list
    )
    # The note's verdict: which fields ERRORED (``kind == "error"``, decided once in
    # ``GenerationStatus.of``) and which were blocked — the counts below are derived from it —
    # or ``broken``: the note broke partway through (a gate, a commit or a media write raised).
    # Whatever a broken note DID generate before that is still carried here and still written:
    # the provider was already paid for it, and a note whose fourth field could not be stored
    # is not a reason to throw away the three that could. It is counted as ``failed`` either
    # way, so the user is told; the difference is whether the work survives.
    status: GenerationStatus = field(default_factory=GenerationStatus)
    blocked_examples: list[str] = field(default_factory=list)
    # "<field> — <chain trace>" for this note's failed/unproductive fields (bounded; see
    # ``BatchSummary``), so the summary can name one instead of only counting it.
    error_examples: list[str] = field(default_factory=list)
    unfilled_examples: list[str] = field(default_factory=list)
    # Count of this note's fields whose chain declined all the way through (nothing broke).
    unfilled: int = 0
    # Count of this note's fields a non-first tool in the chain produced.
    tool_fallbacks: int = 0
    # The note's tags + status field when it was planned (see ``NotePlan.marks``).
    marks: NoteMarks = field(default_factory=NoteMarks)

    @property
    def failed(self) -> bool:
        """The whole note broke (see ``status``)."""
        return self.status.broken

    @property
    def blocked(self) -> int:
        """How many of this note's fields waited on a missing prerequisite."""
        return len(self.status.blocked_fields)

    @property
    def field_failures(self) -> int:
        """How many of this note's fields errored and were isolated (siblings still ran)."""
        return len(self.status.failed_fields)

    @property
    def attempted(self) -> bool:
        """Whether the run had any work for this note (False for a plain "skipped")."""
        return bool(
            self.failed
            or self.results
            or self.blocked
            or self.field_failures
            or self.unfilled
        )


class LiveNote:
    """One in-flight note: its plan, its :class:`NoteRun`, and its memoised materializer.

    Exists so the cohort loop can isolate a single note's failure. Anything a note's own gates
    or commit raise marks THAT note broken and lets the cohort carry on; without it, one bad
    note takes down every note sharing its wave, which the batch would then report — via
    ``on_failure`` — as the whole selection failing.
    """

    def __init__(
        self,
        plan: NotePlan,
        run: NoteRun,
        materialize: Callable[[SmartNotesFieldRule, GenerationResult], str],
    ) -> None:
        self.plan = plan
        self.run = run
        self.materialize = materialize
        self.broken = False

    @property
    def resolved(self) -> bool:
        """Whether this note needs no further round (finished, or broken)."""
        return self.broken or self.run.done

    def next_works(self, service: GenerationService) -> list[FieldWork]:
        """This note's field work for the next dependency level (empty when it broke)."""
        try:
            return list(service.works_for(self.run))
        except Exception:
            logger.exception(
                "smart_notes: failed to plan the next fields of note %s", self.plan.nid
            )
            self.broken = True
            return []

    def commit(self, outcomes: list[Any]) -> None:
        """Apply the level's outcomes (chaining + media), on the caller's thread."""
        if self.broken:
            return  # its gates never ran this round, so there is nothing to apply
        try:
            self.run.commit(outcomes)
        except Exception:
            logger.exception("smart_notes: failed to generate note %s", self.plan.nid)
            self.broken = True

    def outcome(self) -> NoteOutcome:
        """Turn the finished run into the outcome the main thread writes and counts.

        A BROKEN note still reports the results it had already committed. Discarding them threw
        away fields the provider had been paid for — and, for the media ones among them, left
        the bytes in the collection folder with no note referencing them — purely because a
        LATER field's write raised. It stays counted as ``failed``, which is the honest report;
        it just no longer loses the work.
        """
        results, blocked, failed = self.run.finish()
        if self.broken:
            return NoteOutcome(
                self.plan.nid,
                materialize=self.materialize,
                results=results,
                status=GenerationStatus(broken=True),
                marks=self.plan.marks,
            )
        for item in failed:
            # WARNING for a chain that BROKE, INFO for one that merely declined — and never
            # DEBUG, which is off in a normal profile. The summary tooltip names two of these;
            # the log is where the user goes for the rest, so it has to be there to find.
            logger.log(
                logging.WARNING if item.kind == "error" else logging.INFO,
                "smart_notes: field %r on note %s produced nothing (%s) — %s",
                item.field,
                self.plan.nid,
                item.kind,
                item.error,
            )
        return NoteOutcome(
            self.plan.nid,
            materialize=self.materialize,
            results=results,
            # Complete (it may clear tags) only when the run judged every field of the note.
            status=GenerationStatus.of(blocked, failed, complete=self.plan.whole_note),
            blocked_examples=[
                t(
                    "{field} needs {missing}",
                    "{field} cần {missing}",
                    field=item.target_field,
                    missing=", ".join(item.missing),
                )
                for item in blocked[:MAX_EXAMPLES]
            ],
            # Sliced AFTER the kind filter, not before: a note whose first two failures are
            # errors still has to be able to name an unproductive field further down the list.
            error_examples=failure_examples(failed, "error"),
            unfilled_examples=failure_examples(failed, "unproductive"),
            # A chain that ended empty-handed is only an ERROR when a tool actually broke;
            # "every tool declined" is its own, blameless outcome.
            unfilled=sum(1 for item in failed if item.kind != "error"),
            tool_fallbacks=sum(
                1 for rule, result in results if fell_back(rule, result)
            ),
            marks=self.plan.marks,
        )
