"""The batch driver (:class:`BatchGenerator`): many notes generated together, off the main thread.

The shape of a run is **cohort → round → wave**:

* a **cohort** is up to N notes sharing one note-type config, so their dependency levels line
  up (in the real collections this feature targets, every note of a type has the same shape);
* a **round** advances every unfinished run in the cohort by exactly one dependency level;
* the **wave** is that round's field work from every note, dispatched together — and, when
  K-note batching is on, planned so that several notes' copies of the SAME field travel as one
  provider call (:mod:`~omnia.plugins.intelligence.smart_notes.engine.batching`).

Everything except the wave runs on this one background (driver) thread: the gates, the commit,
and therefore every ``materialize`` — which is what keeps media writes single-threaded and
keeps a media write off the pool. Results are written back to notes on the main thread, as
before. A cancel is honoured between COHORTS, so a note is never left half-walked.

The pure planning/selection logic lives in ``engine``; this module is the Anki glue tying
that to the threading + progress seams in ``core/system/anki_compat``; the write-back is
:class:`~.write_back.BatchWriteBack`'s.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.dispatch import SEQUENTIAL_DISPATCH
from omnia.core.system.concurrency.pool import pooled_dispatch
from omnia.plugins.intelligence.smart_notes.engine import (
    GenerationService,
    applies_to_deck,
    dedupe_preserving_order,
)
from omnia.plugins.intelligence.smart_notes.engine.batching import (
    SOLO_PLANNER,
    run_wave,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.item import (
    LiveNote,
    NoteOutcome,
    NotePlan,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.materializer import (
    note_materializer,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.summary import (
    BatchSummary,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.write_back import (
    BatchWriteBack,
)
from omnia.plugins.intelligence.smart_notes.generation.progress import (
    ProgressSurface,
    Silent,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    GenerationStatus,
    NoteMarks,
    StatusRecorder,
    judges_whole_note,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    GeneratedNoteWriter,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import ALWAYS

if TYPE_CHECKING:
    from omnia.core.system.concurrency.dispatch import Dispatch
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesNoteTypeConfig,
        SmartNotesSettings,
    )
    from omnia.plugins.intelligence.smart_notes.engine.batching import (
        FieldWork,
        WavePlanner,
    )


logger = get_logger("smart_notes")


# Never publish progress to the Qt main thread more often than this. With many notes in flight
# rounds complete quickly, and an update per round would post hundreds of closures a second at
# the main thread for a bar the user cannot read that fast.
_PROGRESS_INTERVAL_SECONDS = 0.25


class _ProgressReporter:
    """Counts committed notes, monotonically and rarely, and hands the count to a surface.

    The counter is only ever advanced from the single driver thread, at commit, so it needs no
    lock and cannot go backwards — the "bar jumps around" failure mode of overlapping notes is
    designed out rather than patched.

    Publishes are coalesced: a bar nobody can read that fast gains nothing from hundreds of
    updates a second, and keeping the throttle here rather than in each surface is what stops
    two surfaces from disagreeing about how often "often" is.

    The LAST note always publishes, whatever the clock says — a batch that ends between ticks
    would otherwise leave its final frame one note short for as long as anyone is looking.
    """

    def __init__(self, total: int, surface: ProgressSurface) -> None:
        self._total = total
        self._surface = surface
        self._done = 0
        # None, NOT 0.0. `time.monotonic()` counts from an arbitrary origin — on Linux, boot —
        # so `now - 0.0` is only reliably "a long time" on a machine that has been up a while.
        # On a freshly started one it is a few seconds, and the FIRST update was throttled away:
        # a batch showed nothing at all until its last note. A sentinel says "never published"
        # without asking the clock what it means.
        self._last_published: Optional[float] = None

    def advance(self, count: int) -> None:
        """Record ``count`` more finished notes and publish if it is time to."""
        if count <= 0:
            return
        self._done += count
        now = time.monotonic()
        if (
            self._last_published is not None
            and now - self._last_published < _PROGRESS_INTERVAL_SECONDS
            and self._done < self._total
        ):
            return
        self._last_published = now
        self._surface.publish(self._done, self._total)


def _cohorts(plans: list[NotePlan], size: int) -> Iterator[list[NotePlan]]:
    """Group ``plans`` into runs of at most ``size`` notes sharing ONE note-type config.

    Sharing a config is what makes a cohort worth overlapping: the notes then have the same
    dependency shape, so their levels line up and a round is not spent waiting for one note's
    fifth level while another has only one. It is also what makes K-note batching possible at
    all — every note in a round is then at the same dependency level, so the copies of one field
    that a chunk merges really are the same field with the same template.

    ``size`` is DERIVED, never a setting of its own: workers × notes-per-call
    (:meth:`~omnia.plugins.intelligence.smart_notes.config.SmartNotesSettings.wave_width`), so a
    wave of K-note calls fills EVERY worker. The wider of the two alone (16 for 16 workers and
    K = 10) left one or two calls in flight, whatever the worker count said: measured at 6–7
    notes a minute with the server mostly idle.
    """
    size = max(1, size)
    cohort: list[NotePlan] = []
    note_type = ""
    for plan in plans:
        if cohort and (plan.config.note_type != note_type or len(cohort) >= size):
            yield cohort
            cohort = []
        note_type = plan.config.note_type
        cohort.append(plan)
    if cohort:
        yield cohort


class BatchGenerator:
    """Runs smart-notes generation over many notes, cancellable between cohorts.

    Args:
        service: Generates each note's fields.
        settings: What this run makes.
        full_settings: The settings ``settings`` were narrowed from (the Browser job's picked
            fields), or ``None`` when the run makes every field. A note's verdict may CLEAR a
            status tag only when the run judged all of the note's fields
            (:func:`~omnia.plugins.intelligence.smart_notes.generation.records.gen_status.judges_whole_note`),
            and only the full settings say what "all" is: the narrowed ones have switched the
            fields the job left out off.
    """

    def __init__(
        self,
        service: GenerationService,
        settings: SmartNotesSettings,
        full_settings: Optional[SmartNotesSettings] = None,
    ) -> None:
        self._service = service
        self._settings = settings
        self._full_settings = settings if full_settings is None else full_settings
        self._writes = BatchWriteBack(
            GeneratedNoteWriter(StatusRecorder.for_settings(settings))
        )

    def run(
        self,
        note_ids: list[int],
        on_done: Callable[[BatchSummary], None],
        *,
        surface: Optional[ProgressSurface] = None,
        on_generated: Optional[Callable[[], None]] = None,
        planner: Optional[WavePlanner] = None,
    ) -> None:
        """Generate smart fields for ``note_ids`` in the background, then call ``on_done``.

        Reads each note's fields + selects its enabled rules on the main thread, starts the
        progress surface, then generates off-thread (honouring cancel), and finally writes
        results + reports a summary on the main thread.

        Args:
            note_ids: The notes to process (deduped here; cards of one note collapse to it).
            on_done: Main-thread callback receiving the :class:`BatchSummary`.
            surface: Where to report progress, and whether a Stop was asked for. The Browser's
                job passes a :class:`~omnia.plugins.intelligence.smart_notes.generation.browser.JobSlice`
                (the Smart Notes card's bar); background auto-generation reports nowhere
                (:class:`~omnia.plugins.intelligence.smart_notes.generation.progress.Silent`, the
                default) — a summary tooltip still reports the result.
            on_generated: Main-thread callback once generation is over and the WRITE begins
                (which may be held while the learner reviews): a caller running many batches
                starts the next one here instead of waiting for the write.
            planner: The wave planner to use (one carried across a caller's batches keeps
                what it learned, such as a field pinned to single-note calls); a fresh one
                by default.
        """
        progress = surface if surface is not None else Silent()
        plans, deck_skipped = self._build_plans(dedupe_preserving_order(note_ids))
        if not plans:
            on_done(BatchSummary(skipped=deck_skipped))
            return

        total = len(plans)
        # Batch overwrite is driven by ``regenerate_when_batching``: when set, the batch
        # regenerates fields it already filled (ignoring per-field overwrite).
        force_overwrite = self._settings.regenerate_when_batching
        # Separate question from `force_overwrite`: that one says filled fields should be
        # refreshed, this one says whose work may be destroyed doing it.
        overwrite_scope = str(getattr(self._settings, "overwrite_scope", ALWAYS))
        workers = self._settings.workers()
        # The env knob's width, or 1 when it is -1 (batching off) — see
        # SmartNotesSettings.notes_per_call. It ships at 10, not off.
        notes_per_call = self._settings.notes_per_call()
        # One planner for the whole run: it carries the per-field output budget, which is only
        # worth learning if it survives from one chunk to the next.
        if planner is None:
            planner = self._service.batch_planner(notes_per_call=notes_per_call)
        progress.start(total)

        def op() -> tuple[list[NoteOutcome], bool]:
            # The pool is built HERE, inside the QueryOp body, and torn down before this
            # returns (pooled_dispatch's finally). Issuing more QueryOps instead would change
            # nothing: Anki runs them all on one single-worker executor.
            with pooled_dispatch(workers) as dispatch:
                return self._generate(
                    plans,
                    total,
                    force_overwrite=force_overwrite,
                    overwrite_scope=overwrite_scope,
                    progress=progress,
                    dispatch=dispatch,
                    planner=planner,
                    cohort_size=self._settings.wave_width(),
                )

        def on_success(result: tuple[list[NoteOutcome], bool]) -> None:
            outcomes, cancelled = result

            def finished(summary: BatchSummary) -> None:
                summary.skipped += deck_skipped
                summary.cancelled = cancelled
                # Runs on every path out of the write (`BatchWriteBack.write` guarantees it is
                # called exactly once), so a surface is always finished.
                progress.finish()
                on_done(summary)

            if on_generated is not None:
                on_generated()
            self._writes.write(outcomes, finished, progress)

        def on_failure(exc: Exception) -> None:
            progress.finish()
            logger.exception("smart_notes batch failed")
            on_done(
                BatchSummary(failed=total, failed_note_ids=[plan.nid for plan in plans])
            )

        # uses_collection=False is the whole reason a batch no longer freezes Anki behind a
        # modal "Processing…". Anki serialises every collection operation through ONE thread, so
        # holding it for the minutes this takes made the editor's own saves, and any other
        # collection work, queue behind the entire batch — and anything pending more than half a
        # second gets that window put over the app until it clears.
        #
        # The op qualifies because it is network and compute: the single piece of collection
        # access inside it is the media write in `materialize`, and `add_media_file` marshals
        # that to the main thread for the length of one file.
        anki_compat.run_in_background(
            op, on_success=on_success, on_failure=on_failure, uses_collection=False
        )

    def _build_plans(self, note_ids: list[int]) -> tuple[list[NotePlan], int]:
        """Select the generatable plans; return ``(plans, deck_skipped)``.

        A note with no config / no generatable field is dropped silently. A note whose config
        is deck-scoped and matches NONE of the note's card decks is counted as skipped (it is
        configured + generatable, just out of this config's deck scope).
        """
        plans: list[NotePlan] = []
        deck_skipped = 0
        for nid in note_ids:
            try:
                note = anki_compat.get_note(nid)
            except Exception:
                # The note may have been deleted between selection/queueing and now (e.g. a clip
                # deleted during the gateway's debounce). Skip it rather than aborting the batch.
                logger.exception("smart_notes: batch skipping unreadable note %s", nid)
                continue
            config = self._settings.note_type_config(_note_type_name(note))
            if config is None or not config.generatable_fields():
                continue
            if config.decks and not any(
                applies_to_deck(config, did) for did in anki_compat.note_deck_ids(note)
            ):
                deck_skipped += 1
                continue
            fields = {name: note[name] for name in note.keys()}  # noqa: SIM118
            plans.append(
                NotePlan(
                    nid,
                    config,
                    fields,
                    NoteMarks.read(note),
                    whole_note=self._judges_whole_note(config, fields),
                )
            )
        return plans, deck_skipped

    def _judges_whole_note(
        self, config: SmartNotesNoteTypeConfig, fields: dict[str, str]
    ) -> bool:
        """Whether this run's verdict on a note of ``config`` (holding ``fields``) covers it all.

        True for any run over every field. A narrowed run judges only the fields it makes, so a
        note with another field still empty — maybe blocked or failed by an earlier run — keeps
        its status tags: clearing them was how a run for one field wiped ``blocked`` off notes
        still blocked on another.
        """
        full = self._full_settings.note_type_config(config.note_type) or config
        made = [row.field for row in config.generatable_fields()]
        return judges_whole_note(full, made, fields)

    def _generate(
        self,
        plans: list[NotePlan],
        total: int,
        *,
        force_overwrite: bool,
        overwrite_scope: str,
        progress: ProgressSurface,
        dispatch: Dispatch,
        planner: WavePlanner,
        cohort_size: int,
    ) -> tuple[list[NoteOutcome], bool]:
        """Generate every plan, cohort by cohort; returns the outcomes + the cancelled flag.

        **A cancel lands BETWEEN COHORTS, never inside one.** The flag is polled once per
        cohort, before that cohort starts; the cohort already running is walked to the end of
        its last dependency level. That is the pre-concurrency contract preserved exactly: a
        cancel could only ever land between whole notes, so no note is left with its first two
        levels written and its last three empty — a state the user cannot see, cannot fix
        except by regenerating, and which no summary bucket describes.

        The price is latency: a cancel now takes up to one cohort (at most
        ``workers × K`` notes, generated concurrently) to take effect, against the five
        sequential notes it took before. Cohorts are what the notes are overlapped in, so this
        is the smallest boundary that is also a note boundary.

        Notes in the cohorts that are never started produce NO outcome at all: an outcome with
        no results reads downstream as "we tried and there was nothing to make", and that
        verdict DELETES clipped notes.
        """
        outcomes: list[NoteOutcome] = []
        counter = _ProgressReporter(total, progress)
        for cohort in _cohorts(plans, cohort_size):
            # Asked once per cohort and latched. Every surface answers this from a plain
            # thread-safe flag, so it can be read straight from this background thread.
            if progress.cancelled():
                return outcomes, True
            outcomes.extend(
                self._run_cohort(
                    cohort,
                    force_overwrite=force_overwrite,
                    overwrite_scope=overwrite_scope,
                    dispatch=dispatch,
                    planner=planner,
                    progress=counter,
                )
            )
        return outcomes, False

    def _run_cohort(
        self,
        plans: list[NotePlan],
        *,
        force_overwrite: bool,
        overwrite_scope: str = ALWAYS,
        dispatch: Dispatch = SEQUENTIAL_DISPATCH,
        planner: WavePlanner = SOLO_PLANNER,
        progress: Optional[_ProgressReporter] = None,
    ) -> list[NoteOutcome]:
        """Walk one cohort's notes together, one dependency level per round, to the END.

        Every gate and every commit — and therefore every ``materialize``, hence every
        ``add_media_file`` — runs on THIS thread. Only the generation itself reaches
        ``dispatch``. That is what makes the per-note materializer memo safe without a lock.

        Runs to completion on purpose: a cohort is the unit a cancel is honoured between (see
        :meth:`_generate`), so this loop has no cancel poll and every note it returns has
        walked all of its levels.

        The keyword defaults describe a cohort of one with nothing to report to and nothing to
        batch — run it here, in this thread — which is what a single note is.
        """
        progress = progress or _ProgressReporter(len(plans), Silent())
        # Kept per PLAN, including the ones that could not even be planned, so the outcomes
        # come back in selection order however the cohort actually resolved.
        entries = [
            (
                plan,
                self._start(
                    plan,
                    force_overwrite=force_overwrite,
                    overwrite_scope=overwrite_scope,
                ),
            )
            for plan in plans
        ]
        live = [note for _plan, note in entries if note is not None]
        progress.advance(len(entries) - len(live))

        counted = 0
        while any(not note.resolved for note in live):
            pending = [note for note in live if not note.resolved]
            works: list[FieldWork] = []
            spans: list[tuple[LiveNote, int]] = []
            for note in pending:
                note_works = note.next_works(self._service)
                spans.append((note, len(note_works)))
                works.extend(note_works)
            outcome_slices = run_wave(planner.plan(works), len(works), dispatch)
            offset = 0
            for note, count in spans:
                note.commit(outcome_slices[offset : offset + count])
                offset += count
            finished = sum(1 for note in live if note.resolved)
            progress.advance(finished - counted)
            counted = finished
        return [
            (
                NoteOutcome(
                    plan.nid, status=GenerationStatus(broken=True), marks=plan.marks
                )
                if note is None
                else note.outcome()
            )
            for plan, note in entries
        ]

    def _start(
        self, plan: NotePlan, *, force_overwrite: bool, overwrite_scope: str = ALWAYS
    ) -> Optional[LiveNote]:
        """Build ``plan``'s run, or return None when even planning it failed.

        Compiling the rules can raise (a cyclic config), and one bad note must not abort the
        cohort — the caller turns a None into this note's ``failed`` outcome.
        """
        try:
            # One materializer for the whole note, shared with _write_note below, so a
            # field's media is written once and the chain and the note agree on its name.
            materialize_once = note_materializer(plan.nid)
            run = self._service.make_run(
                plan.config,
                plan.fields,
                allow_empty_fields=self._settings.allow_empty_fields,
                force_overwrite=force_overwrite,
                overwrite_scope=overwrite_scope,
                materialize=materialize_once,
                note_id=plan.nid,
            )
        except Exception:  # one bad note must not abort the rest of the batch
            logger.exception("smart_notes: failed to generate note %s", plan.nid)
            return None
        return LiveNote(plan, run, materialize_once)


def _note_type_name(note: Any) -> str:
    """Return the note's note-type name across Anki versions (``note_type`` / ``model``)."""
    for attr in ("note_type", "model"):
        getter = getattr(note, attr, None)
        if callable(getter):
            data = getter()
            if isinstance(data, dict):
                return str(data.get("name", ""))
    return ""
