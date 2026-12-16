"""Short notices about a long background job, for a learner not looking at it (:class:`ProgressNotifier`).

A job running in the background (the Browser's "Generate Smart Fields…" over thousands of
notes, the derived-field refresh after a sample update) draws a bar on its plugin's card, but
nobody keeps the settings window open for hours. So the job also says, now and then, in one
short line, that it is working and how far it has got:

* **start** — ``Omnia · Generate Smart Fields: running in background · 0 / 4,203 notes``;
* **every 100 notes**, and never more often than once every 2 minutes —
  ``Omnia · Generate Smart Fields: 300 / 4,203 notes · 296 generated · 4 failed · about 2 h
  left``, the time left worked out from this session's own pace;
* **end** — ``Omnia · Generate Smart Fields: done · 4,180 generated · 23 failed``.

A job whose writes lag behind its generation (they wait while the learner reviews) says both:
``Omnia · Generate Smart Fields: 1,200 / 4,203 processed · 880 written (writes wait until you
leave review) · 3 failed · about 40 min left``.

Every note done is a success (``generated``, or the job's own word), a failure, or a skip (the
job had nothing to make for it; named only when there is one).

Anki's tooltip is not modal and goes away by itself, so the notices show while reviewing too.

The lines are English only, at the maintainer's request: they are a progress readout, read in
passing, and stay the same whatever Omnia's interface language is.

Pure: no ``aqt``/``anki`` import; showing and the clock are injected. Main thread only (the
glue posts a worker's counts there).
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from typing import Optional

#: A periodic notice every this many notes.
EVERY_NOTES = 100
#: ...and never two closer together than this.
MIN_GAP_SECONDS = 120.0


class ProgressNotifier:
    """The start, periodic and end notices of one background job.

    Args:
        title: What the job is, as the learner knows it ("Generate Smart Fields").
        show: Shows one line, without blocking anything (Anki's tooltip).
        succeeded: The word for a note that did not fail ("generated", "refreshed").
        clock: Seconds, monotonic.
    """

    def __init__(
        self,
        title: str,
        *,
        show: Callable[[str], None],
        succeeded: str = "generated",
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._title = title
        self._show = show
        self._word = succeeded
        self._clock = clock
        self._total = 0
        self._first_done = 0
        self._started_at = 0.0
        self._next_at = EVERY_NOTES
        self._last_shown: Optional[float] = None

    def started(self, total: int, done: int = 0) -> None:
        """A run of ``total`` notes began, ``done`` of them already done (a resumed job)."""
        self._total = max(0, int(total))
        self._first_done = max(0, int(done))
        self._started_at = self._clock()
        self._next_at = (self._first_done // EVERY_NOTES + 1) * EVERY_NOTES
        self._emit(
            f"Omnia · {self._title}: running in background · "
            f"{self._first_done:,} / {self._total:,} notes"
        )

    def progress(
        self,
        done: int,
        failed: int = 0,
        *,
        written: Optional[int] = None,
        waiting: bool = False,
        skipped: int = 0,
    ) -> None:
        """``done`` notes are done, ``failed`` of them failed; says so when a hundred more are
        done, at most every 2 minutes.

        Args:
            done: Notes the job has finished with so far, whatever came of them.
            failed: Notes that failed, of those done.
            written: Notes whose result is saved, when that lags behind ``done``.
            waiting: Whether the writes are held until the learner leaves the reviewer.
            skipped: Notes the job had nothing to make for, of those done.
        """
        if done < self._next_at:
            return
        self._next_at = (done // EVERY_NOTES + 1) * EVERY_NOTES
        now = self._clock()
        if self._last_shown is not None and now - self._last_shown < MIN_GAP_SECONDS:
            return
        left = self._time_left(done, now)
        suffix = f" · {left}" if left else ""
        if written is not None and written < done:
            held = " (writes wait until you leave review)" if waiting else ""
            self._emit(
                f"Omnia · {self._title}: {done:,} / {self._total:,} processed · "
                f"{written:,} written{held} · {max(0, int(failed)):,} failed{suffix}"
            )
            return
        self._emit(
            f"Omnia · {self._title}: {done:,} / {self._total:,} notes · "
            f"{self._counts(done, failed, skipped)}{suffix}"
        )

    def finished(
        self,
        done: int,
        failed: int = 0,
        *,
        skipped: int = 0,
        stopped: bool = False,
        outcome: str = "",
    ) -> None:
        """The run is over: ``done`` notes done, ``failed`` and ``skipped`` of them neither
        succeeded; ``outcome`` (``"12 notes updated"``) ends the line when the job has one.
        """
        verdict = "stopped" if stopped else "done"
        tail = f" · {outcome}" if outcome else ""
        self._emit(
            f"Omnia · {self._title}: {verdict} · "
            f"{self._counts(done, failed, skipped)}{tail}"
        )

    def _counts(self, done: int, failed: int, skipped: int = 0) -> str:
        failed, skipped = max(0, int(failed)), max(0, int(skipped))
        text = f"{max(0, done - failed - skipped):,} {self._word} · {failed:,} failed"
        return text + (f" · {skipped:,} skipped" if skipped else "")

    def _emit(self, text: str) -> None:
        self._last_shown = self._clock()
        self._show(text)

    def _time_left(self, done: int, now: float) -> str:
        """``about 2 h left`` from this session's pace, or ``""`` before there is one."""
        made = done - self._first_done
        elapsed = now - self._started_at
        if made <= 0 or elapsed <= 0 or done >= self._total:
            return ""
        seconds = (self._total - done) * elapsed / made
        minutes = math.ceil(seconds / 60)
        if minutes <= 1:
            return "about a minute left"
        if minutes < 60:
            return f"about {minutes} min left"
        return f"about {max(1, round(seconds / 3600))} h left"
