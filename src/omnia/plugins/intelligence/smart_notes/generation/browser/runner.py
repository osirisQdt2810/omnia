"""Running the Browser's resumable "generate" job, a chunk at a time (:class:`GenerateJobRunner`).

Each chunk is an ordinary batch (:class:`~omnia.plugins.intelligence.smart_notes.generation.batch.BatchGenerator`)
over the job's narrowed settings, so everything a batch already does holds here unchanged: it
runs off the main thread, pools and K-note batches its provider calls under the provider
limiter, waits for the reviewer before writing, and honours a cancel between cohorts. What the
runner adds is the part a single batch cannot give a run of thousands of notes:

* **resume.** The job is saved before the first chunk and after every chunk is WRITTEN; a
  restart picks it up again (:meth:`GenerateJobRunner.resume`) and repeats at most the chunk in
  flight;
* **one bar for the whole job.** :data:`BATCH_PROGRESS` is started once with the job's total
  and each chunk reports into it (:class:`~.job_slice.JobSlice`); while the job runs, no other
  batch can start, and Stop on the bar ends the job (its saved state is forgotten);
* **notices.** A short tooltip when the job starts, every 100 notes and when it ends, with how
  many notes were generated and how many failed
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
)
from omnia.plugins.intelligence.smart_notes.generation.browser.job_slice import JobSlice
from omnia.plugins.intelligence.smart_notes.generation.browser.store import (
    GenerateJobStore,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
    from omnia.plugins.intelligence.smart_notes.engine import GenerationService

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
        self._running = False
        self._closed = False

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

    # --- the chunk loop ----------------------------------------------------------------------
    def _begin(self, job: GenerateJob) -> None:
        self._running = True
        self._tracker.start(job.total)
        self._tracker.record(job.done)
        self._notifier.started(job.total, job.done)
        self._next(job)

    def _next(self, job: GenerateJob) -> None:
        if self._closed:
            # Profile close / Smart Notes off: kept on disk, the next start resumes it.
            self._end(job)
            return
        if self._tracker.cancelled:
            self._store.clear(job.profile)
            self._end(job, stopped=True)
            return
        if job.finished:
            self._store.clear(job.profile)
            self._end(job, finished=True)
            return
        service, settings = self._service(), self._settings()
        narrowed = job.settings_for(settings) if settings is not None else None
        if service is None or narrowed is None:
            # Kept on disk: the next start resumes it (note types that lost their config end
            # it there instead, with nothing left to make).
            if settings is not None and narrowed is None:
                self._store.clear(job.profile)
            self._end(job)
            return
        size = self._chunk_size or self.chunk_size_for(narrowed)
        chunk = job.next_chunk(max(1, int(size)))
        self._run_batch(
            service,
            narrowed,
            chunk,
            lambda summary: self._after(job, chunk, summary),
            JobSlice(self._tracker, job.done),
        )

    def _after(self, job: GenerateJob, chunk: list[int], summary: BatchSummary) -> None:
        if summary.cancelled:
            # The written part of the chunk is in; Stop ends the job, a close keeps it (and
            # repeats this chunk) — see _next. What failed in that part is still reported.
            self._next(job.with_failed(getattr(summary, "failed_note_ids", ())))
            return
        job = job.without(chunk, getattr(summary, "failed_note_ids", ()))
        self._store.save(job)
        self._tracker.record(job.done)
        self._notifier.progress(job.done, len(job.failed))
        logger.info(
            "smart_notes: generation of %s — %d of %d note(s) done (%s)",
            ", ".join(job.fields),
            job.done,
            job.total,
            summary.message(),
        )
        self._next(job)

    def _end(
        self, job: GenerateJob, *, finished: bool = False, stopped: bool = False
    ) -> None:
        """The run is over; says so (and lists what failed) unless it is only paused."""
        self._running = False
        self._tracker.finish()
        if not (finished or stopped):
            return  # closed, or Smart Notes off: it resumes, and says so, at the next start
        self._notifier.finished(job.done, len(job.failed), stopped=stopped)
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
) -> None:
    """Run one chunk as an ordinary batch."""
    BatchGenerator(service, settings).run(note_ids, on_done, surface=surface)
