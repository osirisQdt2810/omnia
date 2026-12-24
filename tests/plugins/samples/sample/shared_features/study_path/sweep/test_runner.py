"""When sweeps run: debounced, one at a time, the latest answer joined, closed means closed."""

from __future__ import annotations

import logging

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.study_path.sweep import (
    DEBOUNCE_MS,
    FIRST_SWEEP_DELAY_MS,
    PathRunner,
)


class _Job:
    def __init__(self, ran: list) -> None:
        self._ran = ran

    def run(self, col, join_step=None):
        self._ran.append(join_step)
        return "changes"


class _Loop:
    """Timers and collection ops held until a test lets them run."""

    def __init__(self) -> None:
        self.timers: list[tuple[int, object]] = []
        self.ops: list[dict] = []

    def single_shot(self, ms, cb) -> None:
        self.timers.append((ms, cb))

    def run_collection_op(
        self, op, *, on_success=None, on_failure=None, initiator=None
    ):
        self.ops.append(
            {"op": op, "ok": on_success, "fail": on_failure, "who": initiator}
        )

    def fire(self, index: int = -1) -> None:
        _ms, cb = self.timers.pop(index)
        cb()

    def finish(self) -> None:
        job = self.ops.pop(0)
        job["ok"](job["op"](None))

    def fail(self) -> None:
        job = self.ops.pop(0)
        job["fail"](RuntimeError("boom"))


@pytest.fixture
def loop(monkeypatch) -> _Loop:
    loop = _Loop()
    monkeypatch.setattr(anki_compat, "single_shot", loop.single_shot)
    monkeypatch.setattr(anki_compat, "run_collection_op", loop.run_collection_op)
    return loop


@pytest.fixture
def ran() -> list:
    return []


@pytest.fixture
def done() -> list:
    return []


@pytest.fixture
def runner(ran, done) -> PathRunner:
    return PathRunner(lambda: _Job(ran), done.append, logging.getLogger("test"))


class TestTimers:
    def test_the_first_sweep_waits_a_moment(self, loop, runner, ran):
        runner.arm_first()

        assert loop.timers[0][0] == FIRST_SWEEP_DELAY_MS
        loop.fire()
        loop.finish()
        assert ran == [None]

    def test_answers_are_debounced_into_one_sweep_joining_the_last(
        self, loop, runner, ran
    ):
        runner.request_soon(41)
        runner.request_soon(42)

        assert [ms for ms, _cb in loop.timers] == [DEBOUNCE_MS, DEBOUNCE_MS]
        loop.fire(0)  # the first timer is stale: nothing
        assert loop.ops == []
        loop.fire(0)
        loop.finish()
        assert ran == [42]

    def test_a_request_now_drops_a_pending_wait(self, loop, runner, ran):
        runner.request_soon(41)
        runner.request_now()
        loop.finish()
        loop.fire()

        assert ran == [None] and loop.ops == []

    def test_close_makes_armed_timers_do_nothing(self, loop, runner, ran):
        runner.arm_first()
        runner.close()
        loop.fire()
        runner.request_now()

        assert loop.ops == [] and ran == []


class TestOneAtATime:
    def test_a_request_while_running_becomes_one_more_sweep(
        self, loop, runner, ran, done
    ):
        runner.request_now()
        runner.request_now()
        runner.request_now()

        assert len(loop.ops) == 1 and runner.running
        loop.finish()
        assert len(loop.ops) == 1
        loop.finish()
        assert loop.ops == [] and len(done) == 2 and not runner.running

    def test_the_latest_join_step_is_kept(self, loop, runner, ran):
        runner.request_now()
        runner.request_soon(41)
        loop.fire()
        runner.request_soon(42)
        loop.fire()
        loop.finish()
        loop.finish()

        assert ran == [None, 42]

    def test_a_failure_logs_and_moves_on(self, loop, runner, ran, done, caplog):
        runner.request_now()
        runner.request_now()
        with caplog.at_level(logging.ERROR):
            loop.fail()
        assert "sweep failed" in caplog.text
        loop.finish()
        assert len(done) == 1

    def test_a_job_finishing_after_close_is_not_reported(self, loop, runner, done):
        runner.request_now()
        runner.close()
        loop.finish()

        assert done == []

    def test_the_initiator_is_passed_on(self, loop, runner):
        runner.request_now(initiator="reviewer")

        assert loop.ops[0]["who"] == "reviewer"
