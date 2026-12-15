"""Where a batch reports how far it has got (:class:`ProgressSurface`).

The batch runner calls four methods and never asks which surface it has; the caller decides:

* :class:`~omnia.plugins.intelligence.smart_notes.generation.browser.JobSlice` — the Browser's
  resumable job: every chunk counts into one
  :class:`~omnia.core.system.concurrency.progress.JobTracker` published under the plugin's
  progress service and drawn by the Smart Notes card. Nothing is modal, so the learner carries
  on studying while their cards generate.
* :class:`Silent` — nothing at all (background auto-generation from the clippers); it stops
  when the profile closes.

Keeping this out of :mod:`~omnia.plugins.intelligence.smart_notes.generation.batch` is what
makes the choice a caller's rather than a branch, without touching the cohort / round / wave
logic, which is the part that would be expensive to get wrong.

The counting is NOT here. The driver already keeps the only authoritative count (it advances at
commit, on one thread), and a surface that counted for itself would be a second answer to the
same question.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.system.concurrency.shutdown import SHUTDOWN


class ProgressSurface:
    """What a batch can say about itself, and the one question it asks back.

    The base is the do-nothing implementation rather than an abstract class on purpose: a
    surface that has not implemented one of these is silent about it, never broken. A batch
    must not fail because the thing drawing it does not care.
    """

    def start(self, total: int) -> None:
        """A run of ``total`` notes is beginning."""

    def publish(self, done: int, total: int) -> None:
        """``done`` of ``total`` notes have been committed."""

    def hold(self, reason: str) -> None:
        """Say why the job is deliberately not progressing; ``""`` means it is running again.

        A job that is WAITING looks identical to a stuck one from outside, and the difference
        decides whether somebody presses Stop on work that was going to finish by itself.
        """

    def finish(self) -> None:
        """The run is over — successfully, by failure, or by cancellation."""

    def cancelled(self) -> bool:
        """Whether the user has asked to stop. Read between cohorts, never mid-note."""
        return False


class Silent(ProgressSurface):
    """Say nothing, and stop when the profile closes (background auto-generation, the clippers).

    Nobody can press Stop on a batch nobody sees, but Anki still waits for it before it finishes
    closing; the close is its Stop (:data:`~omnia.core.system.concurrency.shutdown.SHUTDOWN`).
    """

    def cancelled(self) -> bool:
        return SHUTDOWN.closing
