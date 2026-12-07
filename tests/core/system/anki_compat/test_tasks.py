"""Background work and the hop to the main thread (``core/system/anki_compat/tasks``)."""

from __future__ import annotations

import types

from omnia.core.system.anki_compat import (
    progress_label,
)


class TestProgressLabel:
    """A background op retitling the progress dialog must not be able to crash Anki.

    ``progress_label`` marshals onto the Qt main thread, so its closure runs LATER, inside
    ``taskman._on_closures_pending`` — which has no try/except of its own. A guard on the
    calling side cannot protect anything that happens there.
    """

    def _mw_with_deferred_taskman(self, monkeypatch):
        """Install a fake ``mw`` whose taskman only STORES the closure, as the real one queues."""
        import aqt

        class _Progress:
            def __init__(self):
                self.labels = []

            def update(self, label=None, **_kwargs):
                self.labels.append(label)

        class _Taskman:
            def __init__(self):
                self.pending = []

            def run_on_main(self, callback):
                self.pending.append(callback)

        class _MW:
            def __init__(self):
                self.progress = _Progress()
                self.taskman = _Taskman()

        window = _MW()
        monkeypatch.setattr(aqt, "mw", window, raising=False)
        return window

    def test_the_label_reaches_the_dialog_on_the_main_thread(self, monkeypatch):
        window = self._mw_with_deferred_taskman(monkeypatch)

        progress_label("voice.onnx: 4.2/63.2 MB (6%)")

        assert window.progress.labels == []  # nothing touched Qt from the worker thread
        window.taskman.pending[0]()  # …until the main thread drains the queue
        assert window.progress.labels == ["voice.onnx: 4.2/63.2 MB (6%)"]

    def test_a_label_queued_before_shutdown_is_dropped_not_raised(self, monkeypatch):
        """Quitting Anki mid-download clears ``aqt.mw`` between the queue and the drain.

        The closure would then evaluate ``None.progress``; unguarded, that surfaces as Anki's
        error dialog with a traceback, for a background op the user never asked about.
        """
        import aqt

        window = self._mw_with_deferred_taskman(monkeypatch)
        progress_label("voice.onnx: 61.0/63.2 MB (96%)")

        monkeypatch.setattr(aqt, "mw", None, raising=False)

        window.taskman.pending[0]()  # must not raise


class TestBorrowingTheMainThreadForTheCollection:
    """For an op that runs OFF Anki's collection thread but still has one call to make.

    Anki serialises collection access through a single thread, and an op that holds it for
    minutes makes everything else queue behind it — which is what put a modal "Processing…"
    over the app for the length of a Smart Notes batch. Releasing that thread is only safe if
    the collection access inside the op goes somewhere Anki considers entitled to it.
    """

    def _window(self, in_main: bool, run):
        class _Taskman:
            def __init__(self):
                self.posted = []

            def run_on_main(self, closure):
                self.posted.append(closure)
                run(closure)

        class _Window:
            def __init__(self):
                self.taskman = _Taskman()

            def inMainThread(self):  # Anki's own method name
                return in_main

        return _Window()

    def test_a_worker_hands_the_work_over_and_gets_the_answer_back(self, monkeypatch):
        import threading

        from omnia.core.system import anki_compat

        ran_on: list = []

        def elsewhere(closure):
            # A real second thread, like Anki's. Running it inline would make "on the main
            # thread" and "on this one" indistinguishable and the test unable to fail.
            thread = threading.Thread(target=closure, name="pretend-main")
            thread.start()
            thread.join(5)

        window = self._window(in_main=False, run=elsewhere)
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        answer = anki_compat.call_on_main_and_wait(
            lambda: ran_on.append(threading.current_thread().name) or "written"
        )

        assert answer == "written"
        assert ran_on == ["pretend-main"]

    def test_on_the_main_thread_it_just_runs(self, monkeypatch):
        # Posting and then waiting would deadlock: the thread that has to run the closure is
        # the one doing the waiting.
        from omnia.core.system import anki_compat

        window = self._window(in_main=True, run=lambda closure: closure())
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        assert anki_compat.call_on_main_and_wait(lambda: "done") == "done"
        assert window.taskman.posted == [], "it queued work behind itself"

    def test_an_exception_comes_back_to_the_caller(self, monkeypatch):
        import pytest

        from omnia.core.system import anki_compat

        def boom():
            raise ValueError("no disk")

        window = self._window(in_main=False, run=lambda closure: closure())
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        with pytest.raises(ValueError, match="no disk"):
            anki_compat.call_on_main_and_wait(boom)

    def test_a_main_thread_that_never_answers_gives_up(self, monkeypatch):
        # Not unbounded: a worker blocked forever on a main thread that will never answer keeps
        # the whole batch alive with nothing to show for it.
        import pytest

        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat.tasks, "_MAIN_THREAD_WAIT_SECONDS", 0.2)
        window = self._window(in_main=False, run=lambda closure: None)
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        with pytest.raises(TimeoutError):
            anki_compat.call_on_main_and_wait(lambda: "never")


class TestQueryCollectionAndWait:
    """A worker's read goes through QueryOp on the collection thread, and waits for it."""

    def _window(self, *, in_main: bool):
        posted: list = []
        window = types.SimpleNamespace(
            col="the collection",
            inMainThread=lambda: in_main,
            taskman=types.SimpleNamespace(run_on_main=posted.append),
        )
        return window, posted

    def test_from_a_worker_it_runs_as_a_query_op_and_returns(self, monkeypatch):
        from omnia.core.system import anki_compat

        window, posted = self._window(in_main=False)
        ops: list = []

        def run_in_background(op, *, on_success, on_failure, **_kwargs):
            ops.append(op)
            on_success(op())

        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        monkeypatch.setattr(anki_compat, "run_in_background", run_in_background)

        import threading

        result: list = []
        worker = threading.Thread(
            target=lambda: result.append(
                anki_compat.query_collection_and_wait(lambda col: f"read {col}", 5)
            )
        )
        worker.start()
        for _ in range(500):
            if posted:
                break
            threading.Event().wait(0.01)
        posted.pop(0)()
        worker.join(5)

        assert result == ["read the collection"] and len(ops) == 1

    def test_a_failed_read_raises_in_the_worker(self, monkeypatch):
        import pytest

        from omnia.core.system import anki_compat

        window, _posted = self._window(in_main=False)
        window.taskman.run_on_main = lambda closure: closure()

        def run_in_background(op, *, on_success, on_failure, **_kwargs):
            on_failure(RuntimeError("collection closed"))

        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        monkeypatch.setattr(anki_compat, "run_in_background", run_in_background)

        with pytest.raises(RuntimeError, match="collection closed"):
            anki_compat.query_collection_and_wait(lambda col: col, 1)

    def test_a_read_that_never_ends_times_out(self, monkeypatch):
        import pytest

        from omnia.core.system import anki_compat

        window, _posted = self._window(in_main=False)
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        with pytest.raises(TimeoutError):
            anki_compat.query_collection_and_wait(lambda col: col, 0.05)

    def test_on_the_main_thread_it_just_reads(self, monkeypatch):
        from omnia.core.system import anki_compat

        window, posted = self._window(in_main=True)
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        assert (
            anki_compat.query_collection_and_wait(lambda col: col) == "the collection"
        )
        assert posted == []
