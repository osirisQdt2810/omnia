"""Off-main-thread work and the hop back: background ops, timers, the progress dialog."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import Any, Optional, TypeVar

from omnia.core.language.i18n import tr
from omnia.core.system import anki_compat

T = TypeVar("T")


# --- threading / scheduling (keep network & heavy work off the Qt main thread) ---------
def run_in_background(
    op: Callable[[], T],
    *,
    on_success: Callable[[T], None],
    on_failure: Optional[Callable[[Exception], None]] = None,
    parent: Optional[Any] = None,
    label: Optional[str] = None,
    uses_collection: bool = True,
) -> None:
    """Run ``op`` off the Qt main thread, then call ``on_success`` back on the main thread.

    Wraps ``aqt.operations.QueryOp`` so features never import ``aqt`` for async work. ``op``
    takes no arguments (do pure compute/network in it); apply results to the collection in
    ``on_success`` (which runs on the main thread).

    Args:
        op: The background callable returning a result.
        on_success: Main-thread callback receiving the result.
        on_failure: Optional main-thread callback receiving an exception.
        parent: Qt parent for the operation (defaults to ``mw``).
        label: Optional progress-dialog label (a :class:`~omnia.core.language.i18n.Text` is shown in
            Omnia's current language).
        uses_collection: Whether ``op`` touches the collection. **False takes Anki's word for
            it**: ``TaskManager`` owns exactly one collection thread
            (``ThreadPoolExecutor(max_workers=1)``), so every collection operation in the whole
            app is serialised through it, and an op that holds it for minutes makes everything
            else queue behind it. Anki shows a modal "Processing…" for anything pending more
            than half a second (``ProgressManager._maybeShow``), so a long op does not merely
            delay the next collection operation — it puts a window over the app that stays
            until the op finishes.

            Pass False ONLY for an op that is genuinely network or compute, and marshal any
            collection access inside it to the main thread (see :func:`call_on_main_and_wait`).
            The flag is not a performance hint; getting it wrong means two threads in the
            backend at once.
    """
    from aqt.operations import QueryOp

    mw = anki_compat.main_window()
    query = QueryOp(parent=parent or mw, op=lambda _col: op(), success=on_success)
    if not uses_collection and hasattr(query, "without_collection"):
        # hasattr: `without_collection` arrived after some versions this add-on supports, and
        # its absence costs latency rather than correctness — the op simply keeps the old
        # behaviour of running on the collection thread.
        query = query.without_collection()
    if label:
        query = query.with_progress(tr(label))
    if on_failure is not None and hasattr(query, "failure"):
        query = query.failure(on_failure)
    query.run_in_background()


def run_collection_op(
    op: Callable[[Any], Any],
    *,
    on_success: Optional[Callable[[Any], None]] = None,
    on_failure: Optional[Callable[[Exception], None]] = None,
    parent: Optional[Any] = None,
    initiator: Optional[Any] = None,
) -> None:
    """Run a collection WRITE ``op(col) -> OpChanges`` on the collection thread.

    Wraps ``aqt.operations.CollectionOp``, which, unlike :func:`run_in_background`, tells the
    rest of Anki what changed when it finishes, so the deck list, the Browser and the reviewer's
    queue refresh themselves.

    Args:
        op: Receives the collection; returns the ``OpChanges`` it produced.
        on_success: Main-thread callback receiving that ``OpChanges``.
        on_failure: Main-thread callback receiving the exception. Without one, Anki shows its
            own error dialog.
        parent: Qt parent (defaults to ``mw``).
        initiator: The screen the change came from. That screen is NOT asked to refresh — pass
            the reviewer for a write made while it is on screen, or it reloads the card being
            studied (its audio replays, an auto-flip timer restarts).
    """
    from aqt.operations import CollectionOp

    collection_op = CollectionOp(parent=parent or anki_compat.main_window(), op=op)
    if on_success is not None:
        collection_op = collection_op.success(on_success)
    if on_failure is not None:
        collection_op = collection_op.failure(on_failure)
    collection_op.run_in_background(initiator=initiator)


def update_progress(label: str) -> None:
    """Retitle the progress dialog a :func:`run_in_background` label put up. Main thread only.

    ``QueryOp.with_progress`` takes ONE label and shows it for the whole run, so a job that
    takes minutes sits behind a single unchanging line — which reads as hung, not as working.
    Every long job already produces step-by-step progress; this is what lets that progress
    reach the modal covering the page it would otherwise be written to.

    Safe when no progress dialog is up (Anki's manager no-ops) and when Anki's API differs —
    a cosmetic label must never be able to fail an operation that is otherwise succeeding.
    """
    # Cosmetic only: never worth failing an operation that is otherwise succeeding.
    with contextlib.suppress(Exception):
        anki_compat.main_window().progress.update(label=tr(label))


def run_after(ms: int, callback: Callable[[], None]) -> Any:
    """Schedule ``callback`` on the Qt main thread after ``ms`` ms (one-shot). Returns the timer.

    Parented to the main window: Anki warns that a ``progress.timer`` without a parent is
    deprecated, and Auto Flip arms one per card side. A parented timer lives as long as its
    parent, so it deletes itself once it has fired; one stopped before that should be let go
    with :func:`drop_timer`.
    """
    window = anki_compat.main_window()
    timer: Any = None

    def fire() -> None:
        try:
            callback()
        finally:
            drop_timer(timer)

    timer = window.progress.timer(ms, fire, False, parent=window)
    return timer


def drop_timer(timer: Any) -> None:
    """Stop a :func:`run_after` timer and let Qt delete it (``None`` is fine)."""
    if timer is None:
        return
    # A timer Qt already deleted raises RuntimeError: it is gone either way.
    with contextlib.suppress(RuntimeError):
        timer.stop()
        timer.deleteLater()


def query_collection_and_wait(op: Callable[[Any], T], timeout: float = 15.0) -> T:
    """Run a read-only ``op(col)`` on the collection thread from a worker, and wait for it.

    For a worker that is not a collection operation (the Assistant's answer runs on a thread of
    its own) but needs a short read: the read goes through ``QueryOp`` on Anki's ONE collection
    thread, like every other collection operation, and the Qt main thread only starts it — it
    never runs the query. Called on the main thread it runs ``op`` there directly (waiting for
    the main thread from the main thread would deadlock).

    Raises:
        TimeoutError: The read did not finish within ``timeout`` seconds.
        Exception: Whatever ``op`` raised.
    """
    window = anki_compat.main_window()
    if window is None or window.inMainThread():
        return op(window.col if window is not None else None)

    import threading

    box: dict[str, Any] = {}
    done = threading.Event()

    def finish(key: str, value: Any) -> None:
        box[key] = value
        done.set()

    def start() -> None:
        try:
            anki_compat.run_in_background(
                lambda: op(anki_compat.main_window().col),
                on_success=lambda value: finish("value", value),
                on_failure=lambda exc: finish("error", exc),
            )
        except BaseException as exc:  # carried back to the waiting worker
            finish("error", exc)

    window.taskman.run_on_main(start)
    if not done.wait(timeout):
        raise TimeoutError("the collection read did not finish in time")
    if "error" in box:
        raise box["error"]
    return box["value"]  # type: ignore[no-any-return]


# --- progress dialog (cancellable counted batch) ---------------------------------------
def progress_start(label: str, maximum: int) -> None:
    """Open Anki's progress dialog with a cancel button (call on the main thread)."""
    anki_compat.main_window().progress.start(
        label=tr(label), min=0, max=maximum, immediate=True
    )


def progress_update(label: str, value: int, maximum: int) -> None:
    """Update the progress dialog's label/value (call on the main thread)."""
    anki_compat.main_window().progress.update(label=tr(label), value=value, max=maximum)


def progress_finish() -> None:
    """Close the progress dialog (call on the main thread)."""
    anki_compat.main_window().progress.finish()


def progress_was_cancelled() -> bool:
    """Return whether the user clicked Cancel in the progress dialog."""
    return bool(anki_compat.main_window().progress.want_cancel())


def progress_label(label: str) -> None:
    """Retitle the CURRENTLY-OPEN progress dialog — safe to call from a background thread.

    A long background op already runs under ``run_in_background(..., label=…)``'s spinner, which
    is indeterminate: its label is the only channel the op has to report what it is doing (e.g.
    how far a voice-model download has got). Marshalled onto the Qt main thread because touching
    Qt from a worker thread is a native crash, not a catchable exception.

    The guard lives INSIDE the closure, not around this call: the closure runs later, on the
    main thread, where Anki's ``_on_closures_pending`` has no try/except of its own. A user who
    quits mid-download clears ``aqt.mw``, and an unguarded ``None.progress`` there would raise a
    traceback dialog for a background op they never asked about. A cosmetic label is not worth
    that, so a vanished main window simply drops the update.
    """

    # Resolved now, in the caller's thread: the language is whatever Omnia speaks as it reports.
    text = tr(label)

    def _apply() -> None:
        window = anki_compat.main_window()
        if window is None:
            return
        window.progress.update(label=text)

    anki_compat.run_on_main(_apply)


#: How long a worker waits for the Qt main thread before giving up on a collection call.
#:
#: Generous on purpose. The hop only fails when the main thread is wedged for longer than this,
#: and the cost of being impatient is a dropped media file — where the cost of waiting is a
#: background job that is slow for a moment. Not unbounded, because a worker blocked forever on
#: a main thread that will never answer (a modal the user left open, a profile being closed)
#: would keep the whole batch alive with nothing to show for it.
_MAIN_THREAD_WAIT_SECONDS = 30.0


def call_on_main_and_wait(work: Callable[[], T]) -> T:
    """Run ``work`` on the Qt main thread from a worker, and return what it produced.

    For the one kind of caller that has no alternative: an op running OFF the collection thread
    (``run_in_background(..., uses_collection=False)``) that nevertheless has to touch the
    collection for a moment. Anki's rule is that the collection belongs to one thread at a time;
    this borrows the main thread for the length of one call rather than holding the collection
    thread for the length of a whole job.

    Called ON the main thread it simply runs the work — posting to the queue and then waiting
    for it would deadlock, since the thread that must run the closure is the one waiting.

    Raises:
        TimeoutError: The main thread did not get to it within
            :data:`_MAIN_THREAD_WAIT_SECONDS`.
    """
    window = anki_compat.main_window()
    if window is None or window.inMainThread():
        return work()

    import threading

    box: dict[str, Any] = {}
    done = threading.Event()

    def runner() -> None:
        try:
            box["value"] = work()
        except BaseException as exc:  # carried back to the calling thread
            box["error"] = exc
        finally:
            done.set()

    window.taskman.run_on_main(runner)
    if not done.wait(_MAIN_THREAD_WAIT_SECONDS):
        raise TimeoutError("Anki's main thread did not answer in time")
    if "error" in box:
        raise box["error"]
    return box["value"]  # type: ignore[no-any-return]


def single_shot(milliseconds: int, callback: Callable[[], None]) -> None:
    """Run ``callback`` on the Qt main thread once, after ``milliseconds``.

    Anki's own timer rather than a thread: it is cancelled with the profile, so a pending
    callback cannot fire into a collection that has closed underneath it.
    """
    window = anki_compat.main_window()
    if window is None:
        return
    window.progress.single_shot(milliseconds, callback)


def run_on_main(callback: Callable[[], None]) -> None:
    """Schedule ``callback`` to run on the Qt main thread (from a background thread)."""
    anki_compat.main_window().taskman.run_on_main(callback)
