"""Running the Browser's resumable "generate" job, a chunk at a time (:class:`GenerateJobRunner`).

Each chunk is an ordinary batch (:class:`~omnia.plugins.intelligence.smart_notes.generation.batch.BatchGenerator`)
over the job's narrowed settings, so everything a batch already does holds here unchanged: it
runs off the main thread, pools and K-note batches its provider calls under the provider
limiter, waits for the reviewer before writing, and honours a cancel between cohorts. What the
runner adds is the part a single batch cannot give a run of thousands of notes:

* **resume.** The job is saved before the first chunk and after every chunk is WRITTEN; a
  restart picks it up again (:meth:`GenerateJobRunner.resume`). Only written notes are crossed
  off, so a crash repeats the chunks in flight and nothing is lost; a normal close writes them
  first (``flush_pending_writes``), so it repeats nothing;
* **a pipeline.** A chunk's write waits while the learner reviews (a note write redraws the
  card and loses a typed answer), but the next chunk does not wait for it: generation goes on
  and the generated chunks queue, up to :data:`MAX_QUEUED_NOTES` notes, then generation waits
  too. Leaving the reviewer writes the queue, each chunk sliced on the main thread as ever;
* **one bar for the whole job.** :data:`BATCH_PROGRESS` is started once with the job's total
  and each chunk reports into it (:class:`~.job.JobSlice`); while the job runs, no other
  batch can start, and Stop on the bar ends the job (its saved state is forgotten);
* **notices.** A short tooltip when the job starts, every 100 notes and when it ends, with how
  many notes were generated, written, failed and skipped (nothing to make for them)
  (:class:`~omnia.core.system.concurrency.notifier.ProgressNotifier`); the failed notes' ids are
  logged once at the end, as a search to retry them by;
* **closing is not Stop.** :meth:`GenerateJobRunner.teardown` (profile close, Smart Notes
  switched off) stops after the cohort in flight and KEEPS the saved job, so the next start
  goes on where this one stopped.

It never changes a provider: every field is made by whatever its row is set to use.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.notifier import ProgressNotifier
from omnia.core.system.concurrency.progress import BUSY_RETRY_MS, JobTracker
from omnia.plugins.intelligence.smart_notes.generation.batch import (
    BatchGenerator,
    BatchSummary,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.job import (
    NO_OVERWRITE,
    GenerateJob,
    JobSlice,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.store import (
    GenerateJobStore,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
    from omnia.plugins.intelligence.smart_notes.engine import GenerationService
    from omnia.plugins.intelligence.smart_notes.engine.batching import WavePlanner

logger = get_logger("smart_notes")

#: How far a background batch has got, for anyone drawing it (the Smart Notes card).
#:
#: Module-level rather than per-instance, and that is the point rather than convenience.
#: ``PluginManager.reload`` rebuilds the plugin object — saving a setting is enough to do it —
#: and a tracker owned by the instance would be replaced mid-batch by an empty one, so a running
#: generation would appear to have stopped. A batch outlives the object that started it, so what
#: reports on it has to as well.
BATCH_PROGRESS = JobTracker(Text("Generating", "Đang tạo"))

#: The fewest notes per chunk: a restart repeats at most one chunk.
CHUNK_SIZE = 50
#: A chunk holds this many waves (workers × notes-per-call), so every worker stays busy across
#: a chunk and the one wave left short at its end costs little.
_WAVES_PER_CHUNK = 2
#: How many generated notes may wait for their write (the learner is reviewing) before the
#: next chunk waits too: bounded memory, and a bounded amount of paid work held unwritten.
MAX_QUEUED_NOTES = 2_000
#: The job's name in its notices.
_TITLE = "Generate Smart Fields"


class GenerateJobRunner:
    """Starts, runs and resumes the one resumable job.

    Args:
        service: Returns the generation service now (``None`` while Smart Notes is off).
        settings: Returns the CURRENT Smart Notes settings (main thread).
        store: Where the job is kept between restarts.
        tracker: The batch progress tracker, shared with every other batch.
        profile: Returns the open Anki profile's name (defaults to Anki's own).
        run_batch: Runs one chunk; injected so tests drive the runner without Anki.
        notifier: The job's start / progress / end notices (Anki's tooltip by default).
        chunk_size: Notes per chunk; by default worked out from the settings at each chunk
            (:meth:`chunk_size_for`).
        reviewing: Whether the learner is in the reviewer (the writes wait); Anki's own by
            default.
    """

    def __init__(
        self,
        service: Callable[[], Optional[GenerationService]],
        settings: Callable[[], Optional[SmartNotesSettings]],
        store: GenerateJobStore,
        tracker: JobTracker = BATCH_PROGRESS,
        profile: Optional[Callable[[], str]] = None,
        run_batch: Optional[Callable[..., None]] = None,
        notifier: Optional[ProgressNotifier] = None,
        chunk_size: Optional[int] = None,
        reviewing: Optional[Callable[[], bool]] = None,
    ) -> None:
        self._service = service
        self._settings = settings
        self._store = store
        self._tracker = tracker
        self._profile = profile or anki_compat.profile_name
        self._run_batch = run_batch or _run_batch
        self._notifier = notifier or ProgressNotifier(
            _TITLE, show=lambda text: anki_compat.show_tooltip(text, period_ms=6000)
        )
        self._chunk_size = chunk_size
        self._reviewing = reviewing or anki_compat.reviewing
        self._running = False
        self._closed = False
        self._job: Optional[GenerateJob] = None
        self._generating: Optional[list[int]] = None
        self._queued: list[list[int]] = []
        self._planner: Optional[WavePlanner] = None
        self._pumping = False
        self._pump_again = False

    @staticmethod
    def chunk_size_for(settings: SmartNotesSettings) -> int:
        """Notes per chunk: two waves of the settings' width, never fewer than
        :data:`CHUNK_SIZE`."""
        return max(CHUNK_SIZE, _WAVES_PER_CHUNK * settings.wave_width())

    def teardown(self) -> None:
        """Stop after the cohort in flight; the saved job is kept for the next start.

        Marked closed BEFORE the batch is asked to stop, so the stop reads as a close — which
        keeps the job — and never as the learner's Stop, which forgets it.
        """
        self._closed = True
        if self._running:
            self._tracker.cancel()

    @property
    def pending(self) -> Optional[GenerateJob]:
        """The saved job of the open profile, if there is one."""
        job = self._store.load(self._profile())
        return job if job is not None and job.profile == self._profile() else None

    def start(
        self,
        note_types: Sequence[str],
        fields: Sequence[str],
        note_ids: Sequence[int],
        overwrite: str = NO_OVERWRITE,
    ) -> str:
        """Start a new job; returns ``""`` on success, or why it could not start (shown).

        Main thread only.
        """
        if self._running or self._tracker.active:
            return t(
                "Omnia: a batch is already running.",
                "Omnia: đang có một lượt chạy hàng loạt.",
            )
        if self.pending is not None:
            return t(
                "Omnia: a generation is still waiting to finish; it resumes on its own.",
                "Omnia: một lượt tạo vẫn đang chờ hoàn tất; nó sẽ tự chạy tiếp.",
            )
        job = GenerateJob.new(self._profile(), note_types, fields, note_ids, overwrite)
        if job.finished or not job.fields:
            return t("Omnia: nothing to generate.", "Omnia: không có gì để tạo.")
        self._store.save(job)
        logger.info(
            "smart_notes: generating %s on %d note(s) (overwrite: %s)",
            ", ".join(job.fields),
            job.total,
            job.overwrite,
        )
        self._begin(job)
        return ""

    def resume(self) -> None:
        """Pick a saved job up again (after a restart); main thread only."""
        if self._closed or self._running:
            return
        job = self.pending
        if job is None:
            return
        if self._tracker.active:
            anki_compat.single_shot(BUSY_RETRY_MS, self.resume)
            return
        logger.info(
            "smart_notes: resuming the generation of %s (%d of %d note(s) left)",
            ", ".join(job.fields),
            len(job.remaining),
            job.total,
        )
        self._begin(job)

    # --- the chunk pipeline -----------------------------------------------------------------
    def _begin(self, job: GenerateJob) -> None:
        self._running = True
        self._job = job
        self._generating = None
        self._queued = []
        self._planner = None
        self._tracker.start(job.total)
        self._tracker.record(job.done)
        self._notifier.started(job.total, job.done)
        self._pump()

    def _pump(self) -> None:
        """Start the next chunk's generation when one may start, or end the job when done.

        A loop, not a recursion: a chunk with nothing to make (every note out of its deck
        scope) ends inside :meth:`_pump_once`, and its end asks for the next pump at once; that
        request is taken by this loop, so a long run of such chunks never grows the stack.
        """
        if self._pumping:
            self._pump_again = True
            return
        self._pumping = True
        try:
            self._pump_again = True
            while self._pump_again:
                self._pump_again = False
                self._pump_once()
        finally:
            self._pumping = False

    def _pump_once(self) -> None:
        """One step of :meth:`_pump`.

        One chunk generates at a time; a chunk whose write is held (the learner is reviewing)
        does not stop the next from generating, up to :data:`MAX_QUEUED_NOTES` written-pending
        notes, a bound no chunk takes the queue past. The job ends only once nothing generates
        and nothing waits to be written.
        """
        job = self._job
        if job is None or self._generating is not None:
            return
        idle = not self._queued
        if self._closed:
            if idle:
                self._end(job)  # kept on disk: the next start resumes it
            return
        if self._tracker.cancelled:
            if idle:
                self._store.clear(job.profile)
                self._end(job, stopped=True)
            return
        claimed = {nid for chunk in self._queued for nid in chunk}
        todo = [nid for nid in job.remaining if nid not in claimed]
        if not todo:
            if idle:
                self._store.clear(job.profile)
                self._end(job, finished=True)
            return
        if len(claimed) >= MAX_QUEUED_NOTES:
            return  # bounded: generation waits for the queued writes
        service, settings = self._service(), self._settings()
        narrowed = job.settings_for(settings) if settings is not None else None
        if service is None or settings is None or narrowed is None:
            if idle:
                # Kept on disk: the next start resumes it (note types that lost their config
                # end it there instead, with nothing left to make).
                if settings is not None and narrowed is None:
                    self._store.clear(job.profile)
                self._end(job)
            return
        if self._planner is None:
            # One planner for the whole job: what it learns (a field pinned to single-note
            # calls after an unusable batched answer) holds for every chunk, not just one.
            self._planner = service.batch_planner(
                notes_per_call=narrowed.notes_per_call()
            )
        size = self._chunk_size or self.chunk_size_for(narrowed)
        room = MAX_QUEUED_NOTES - len(claimed)
        chunk = todo[: max(1, min(int(size), room))]
        self._generating = chunk
        self._run_batch(
            service,
            narrowed,
            chunk,
            lambda summary: self._written(chunk, summary),
            JobSlice(self._tracker, job.done + len(claimed)),
            on_generated=lambda: self._generated(chunk),
            planner=self._planner,
            full_settings=settings,
        )

    def _generated(self, chunk: list[int]) -> None:
        """A chunk is generated and its write has begun (maybe held): start the next one."""
        if self._generating is chunk:
            self._generating = None
            self._queued.append(chunk)
        self._report()
        self._pump()

    def _written(self, chunk: list[int], summary: BatchSummary) -> None:
        """A chunk's write is over: cross its notes off (unless it was stopped short)."""
        if self._generating is chunk:
            self._generating = (
                None  # ended without a write (nothing to make, or a failure)
            )
        elif chunk in self._queued:
            self._queued.remove(chunk)
        job = self._job
        if job is None:
            return
        failed = getattr(summary, "failed_note_ids", ())
        if summary.cancelled:
            # The written part is in; the rest is not crossed off (a close repeats it, Stop
            # ends the job). What failed in that part is still reported.
            job = job.with_failed(failed)
        else:
            job = job.without(
                chunk, failed, skipped=int(getattr(summary, "skipped", 0))
            )
            self._store.save(job)
            logger.info(
                "smart_notes: generation of %s — %d of %d note(s) written (%s)",
                ", ".join(job.fields),
                job.done,
                job.total,
                summary.message(),
            )
        self._job = job
        self._report()
        self._pump()

    def _report(self) -> None:
        job = self._job
        if job is None:
            return
        generated = job.done + sum(len(chunk) for chunk in self._queued)
        self._tracker.record(generated)
        self._notifier.progress(
            generated,
            len(job.failed),
            written=job.done,
            skipped=job.skipped,
            waiting=bool(self._queued) and self._reviewing(),
        )

    def _end(
        self, job: GenerateJob, *, finished: bool = False, stopped: bool = False
    ) -> None:
        """The run is over; says so (and lists what failed) unless it is only paused."""
        self._running = False
        self._job = None
        self._planner = None
        self._tracker.finish()
        if not (finished or stopped):
            return  # closed, or Smart Notes off: it resumes, and says so, at the next start
        self._notifier.finished(
            job.done, len(job.failed), skipped=job.skipped, stopped=stopped
        )
        logger.info(
            "smart_notes: generation of %s %s — %d of %d note(s), %d failed",
            ", ".join(job.fields),
            "stopped" if stopped else "done",
            job.done,
            job.total,
            len(job.failed),
        )
        if job.failed:
            logger.warning(
                "smart_notes: %d note(s) failed; search the Browser for them: nid:%s",
                len(job.failed),
                ",".join(str(nid) for nid in job.failed),
            )


def _run_batch(
    service: GenerationService,
    settings: SmartNotesSettings,
    note_ids: list[int],
    on_done: Callable[[BatchSummary], None],
    surface: Any,
    *,
    on_generated: Callable[[], None],
    planner: Optional[WavePlanner],
    full_settings: SmartNotesSettings,
) -> None:
    """Run one chunk as an ordinary batch over ``settings``, the job's narrowing of
    ``full_settings`` (a note's verdict is judged against the full ones)."""
    BatchGenerator(service, settings, full_settings).run(
        note_ids, on_done, surface=surface, on_generated=on_generated, planner=planner
    )
