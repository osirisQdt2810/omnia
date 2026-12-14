"""One chunk's progress, reported as part of the whole job (:class:`JobSlice`).

Pure: no ``aqt``/``anki`` import.

The runner hands each chunk to the ordinary batch, which reports "12 of 50". The learner is
watching the job — "1,212 of 4,200" — so this surface shifts every count by the notes already
done and leaves starting and finishing the bar to the runner, which owns the whole job.
"""

from __future__ import annotations

from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.generation.progress import ProgressSurface


class JobSlice(ProgressSurface):
    """A chunk's progress written into the job's tracker.

    Args:
        tracker: The job's tracker (started and finished by the runner).
        offset: How many notes of the job were done before this chunk.
    """

    def __init__(self, tracker: JobTracker, offset: int) -> None:
        self._tracker = tracker
        self._offset = offset

    def publish(self, done: int, total: int) -> None:
        self._tracker.record(self._offset + done)

    def hold(self, reason: str) -> None:
        self._tracker.hold(reason)

    def cancelled(self) -> bool:
        return self._tracker.cancelled
