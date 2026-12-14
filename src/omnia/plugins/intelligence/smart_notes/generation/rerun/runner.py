"""Running a resumable "regenerate these fields" job, a chunk at a time (:class:`RerunJobRunner`).

Each chunk is an ordinary batch (:class:`~omnia.plugins.intelligence.smart_notes.generation.batch.BatchGenerator`)
over the job's narrowed settings, so everything a batch already does holds here unchanged: it
runs off the main thread, pools and K-note batches its provider calls under the provider
limiter, waits for the reviewer before writing, and honours a cancel between cohorts. What the
runner adds is the part a single batch cannot give a run of thousands of notes:

* **resume.** The job is saved before the first chunk and after every chunk is WRITTEN; a
  restart picks it up again (:meth:`resume`) and repeats at most the chunk in flight;
* **one bar for the whole job.** The shared batch tracker is started once with the job's total
  and each chunk reports into it (:class:`~.job_slice.JobSlice`); while the job runs, no other
  batch can start, and Stop on the bar ends the job (its saved state is forgotten).

It never changes a provider: every field is made by whatever its row is set to use.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.generation.batch import (
    BatchGenerator,
    BatchSummary,
)
from omnia.plugins.intelligence.smart_notes.generation.rerun.job import RerunJob
from omnia.plugins.intelligence.smart_notes.generation.rerun.job_slice import JobSlice
from omnia.plugins.intelligence.smart_notes.generation.rerun.store import (
    RerunJobStore,
)

if TYPE_CHECKING:
    from omnia.core.system.concurrency.progress import JobTracker
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
    from omnia.plugins.intelligence.smart_notes.engine import GenerationService

logger = get_logger("smart_notes")

#: Notes per chunk: small enough that a restart repeats little, large enough that the batch's
#: K-note requests stay full.
CHUNK_SIZE = 50
#: How long a resume waits before asking again while another batch holds the tracker.
_RETRY_MS = 30_000


class RerunJobRunner:
    """Starts, runs and resumes the one resumable job.

    Args:
        service: Returns the generation service now (``None`` while Smart Notes is off).
        settings: Returns the CURRENT Smart Notes settings (main thread).
        store: Where the job is kept between restarts.
        tracker: The batch progress tracker, shared with every other batch.
        profile: Returns the open Anki profile's name (defaults to Anki's own).
        run_batch: Runs one chunk; injected so tests drive the runner without Anki.
    """

    def __init__(
        self,
        service: Callable[[], Optional[GenerationService]],
        settings: Callable[[], Optional[SmartNotesSettings]],
        store: RerunJobStore,
        tracker: JobTracker,
        profile: Optional[Callable[[], str]] = None,
        run_batch: Optional[Callable[..., None]] = None,
    ) -> None:
        self._service = service
        self._settings = settings
        self._store = store
        self._tracker = tracker
        self._profile = profile or _profile_name
        self._run_batch = run_batch or _run_batch
        self._running = False
        self._closed = False

    def teardown(self) -> None:
        """Stop after the chunk in flight; the saved job is kept for the next start."""
        self._closed = True

    @property
    def pending(self) -> Optional[RerunJob]:
        """The saved job of the open profile, if there is one."""
        job = self._store.load()
        return job if job is not None and job.profile == self._profile() else None

    def start(
        self, note_type: str, fields: Sequence[str], note_ids: Sequence[int]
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
                "Omnia: a regeneration is still waiting to finish; it resumes on its own.",
                "Omnia: một lượt tạo lại vẫn đang chờ hoàn tất; nó sẽ tự chạy tiếp.",
            )
        job = RerunJob.new(self._profile(), note_type, fields, note_ids)
        if job.finished or not job.fields:
            return t("Omnia: nothing to regenerate.", "Omnia: không có gì để tạo lại.")
        self._store.save(job)
        logger.info(
            "smart_notes: regenerating %s on %d %s note(s)",
            ", ".join(job.fields),
            job.total,
            note_type,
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
            anki_compat.single_shot(_RETRY_MS, self.resume)
            return
        logger.info(
            "smart_notes: resuming the regeneration of %s (%d of %d note(s) left)",
            job.note_type,
            len(job.remaining),
            job.total,
        )
        self._begin(job)

    # --- the chunk loop ----------------------------------------------------------------------
    def _begin(self, job: RerunJob) -> None:
        self._running = True
        self._tracker.start(job.total)
        self._tracker.record(job.done)
        self._next(job)

    def _next(self, job: RerunJob) -> None:
        if self._tracker.cancelled:
            self._store.clear()
            self._end(
                t(
                    "Omnia: regeneration stopped after {done} of {total} note(s).",
                    "Omnia: đã dừng tạo lại sau {done}/{total} note.",
                    done=job.done,
                    total=job.total,
                )
            )
            return
        if job.finished:
            self._store.clear()
            self._end(
                t(
                    "Omnia: regenerated {fields} on {total} note(s).",
                    "Omnia: đã tạo lại {fields} trên {total} note.",
                    fields=", ".join(job.fields),
                    total=job.total,
                )
            )
            return
        service, settings = self._service(), self._settings()
        narrowed = job.settings_for(settings) if settings is not None else None
        if self._closed or service is None or narrowed is None:
            # Kept on disk: the next start resumes it (a note type that lost its config ends
            # it there instead, with nothing left to make).
            if settings is not None and narrowed is None:
                self._store.clear()
            self._end("")
            return
        chunk = job.next_chunk(CHUNK_SIZE)
        self._run_batch(
            service,
            narrowed,
            chunk,
            lambda summary: self._after(job, chunk, summary),
            JobSlice(self._tracker, job.done),
        )

    def _after(self, job: RerunJob, chunk: list[int], summary: BatchSummary) -> None:
        if summary.cancelled:
            # The written part of the chunk is in; the job ends here (see _next).
            self._next(job)
            return
        job = job.without(chunk)
        self._store.save(job)
        self._tracker.record(job.done)
        logger.info(
            "smart_notes: regeneration of %s — %d of %d note(s) done (%s)",
            job.note_type,
            job.done,
            job.total,
            summary.message(),
        )
        self._next(job)

    def _end(self, message: str) -> None:
        self._running = False
        self._tracker.finish()
        if message:
            logger.info("smart_notes: %s", message)
            anki_compat.show_tooltip(message, period_ms=8000)


def _profile_name() -> str:
    """The open Anki profile's name (a saved job belongs to one profile's note ids)."""
    try:
        return str(anki_compat.main_window().pm.name or "")
    except Exception:  # no main window (shutdown): no profile to match
        return ""


def _run_batch(
    service: GenerationService,
    settings: SmartNotesSettings,
    note_ids: list[int],
    on_done: Callable[[BatchSummary], None],
    surface: Any,
) -> None:
    """Run one chunk as an ordinary batch."""
    BatchGenerator(service, settings).run(note_ids, on_done, surface=surface)
