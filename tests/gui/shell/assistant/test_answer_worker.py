"""One answer off the main thread: batched pieces, Stop, one request at a time."""

from __future__ import annotations

from omnia.core.intelligence.assistant import (
    AssistantReply,
    Begin,
    Chunk,
    Final,
    ReplyKind,
)
from omnia.gui.shell.assistant import AnswerWorker


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def _worker(clock=None, spawn=None):
    posted: list = []
    worker = AnswerWorker(
        posted.append,
        spawn=spawn or (lambda work: work()),
        clock=clock or _Clock(),
    )
    return worker, posted


def _drain(posted) -> None:
    while posted:
        posted.pop(0)()


class TestBatches:
    def test_pieces_inside_80_ms_are_sent_together(self):
        clock = _Clock()

        def run(_stop):
            yield Begin()
            for step in (0.01, 0.02, 0.09, 0.1):
                clock.now = step
                yield Chunk(f"{step} ")
            yield Final(AssistantReply(ReplyKind.ANSWER))

        worker, posted = _worker(clock)
        seen: list = []
        worker.ask(run, lambda request, event: seen.append(event))
        _drain(posted)

        texts = [e.text for e in seen if isinstance(e, Chunk)]
        assert texts == ["0.01 0.02 0.09 ", "0.1 "]
        assert isinstance(seen[0], Begin) and isinstance(seen[-1], Final)
        assert not worker.busy


class TestStop:
    def test_a_stopped_request_drops_its_late_events(self):
        held: list = []
        worker, posted = _worker(spawn=held.append)
        seen: list = []
        flags: list = []

        def run(stop):
            flags.append(stop)
            yield Chunk("late")
            yield Final(AssistantReply(ReplyKind.ANSWER))

        worker.ask(run, lambda request, event: seen.append(event))
        worker.stop()
        held[0]()
        _drain(posted)

        assert seen == [] and flags[0]() is True and not worker.busy

    def test_a_new_question_replaces_the_old_one(self):
        held: list = []
        worker, posted = _worker(spawn=held.append)
        seen: list = []

        def run(_stop):
            yield Final(AssistantReply(ReplyKind.ANSWER))

        first = worker.ask(run, lambda r, e: seen.append(r))
        second = worker.ask(run, lambda r, e: seen.append(r))
        for work in held:
            work()
        _drain(posted)

        assert first != second and seen == [second]


class TestFailures:
    def test_a_failure_is_a_final_that_names_no_detail(self):
        def run(_stop):
            raise OSError("permission denied: /Users/someone/guides/x.md")
            yield  # pragma: no cover

        worker, posted = _worker()
        seen: list = []
        worker.ask(run, lambda request, event: seen.append(event))
        _drain(posted)

        assert seen[-1].reply.kind is ReplyKind.FAILED
        assert seen[-1].reply.detail == ""


class TestAProfileClose:
    def test_stops_the_answer_like_the_stop_button(self, monkeypatch):
        from omnia.core.system.concurrency import shutdown
        from omnia.gui.shell.assistant import answer_worker

        registry = shutdown.ShutdownRegistry()
        monkeypatch.setattr(answer_worker, "SHUTDOWN", registry)
        held: list = []
        worker, posted = _worker(spawn=held.append)
        seen: list = []
        flags: list = []

        def run(stop):
            flags.append(stop)
            yield Chunk("late")
            yield Final(AssistantReply(ReplyKind.ANSWER))

        worker.ask(run, lambda request, event: seen.append(event))
        registry.cancel_all()  # profile_will_close
        held[0]()
        _drain(posted)

        assert seen == [] and flags[0]() is True and not worker.busy

    def test_a_finished_answer_is_no_longer_stopped_by_a_close(self, monkeypatch):
        from omnia.core.system.concurrency import shutdown
        from omnia.gui.shell.assistant import answer_worker

        registry = shutdown.ShutdownRegistry()
        monkeypatch.setattr(answer_worker, "SHUTDOWN", registry)
        worker, posted = _worker()

        def run(_stop):
            yield Final(AssistantReply(ReplyKind.ANSWER))

        stops: list = []
        monkeypatch.setattr(worker, "stop", lambda: stops.append(True))
        worker.ask(run, lambda request, event: None)
        _drain(posted)
        stops.clear()  # ask() stops the previous request first
        registry.cancel_all()

        assert stops == []  # the answer that finished let go of its stop

    def test_a_question_asked_during_the_close_never_runs(self, monkeypatch):
        from omnia.core.system.concurrency import shutdown
        from omnia.gui.shell.assistant import answer_worker

        registry = shutdown.ShutdownRegistry()
        monkeypatch.setattr(answer_worker, "SHUTDOWN", registry)
        registry.cancel_all()
        held: list = []
        worker, _posted = _worker(spawn=held.append)

        worker.ask(lambda _stop: iter(()), lambda request, event: None)

        assert held == [] and not worker.busy
