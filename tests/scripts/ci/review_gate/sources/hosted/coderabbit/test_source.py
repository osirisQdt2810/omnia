"""Tests for the bounded wait on CodeRabbit (:class:`CodeRabbitSource`)."""

from __future__ import annotations

from review_gate.pull_request import ApiError
from review_gate.sources.hosted.coderabbit.source import CodeRabbitSource
from review_gate.verdict.outcome import APPROVE, BLOCKING

from tests.scripts.ci.review_gate.recorded import SINCE, RecordedPullRequest


class FakeTime:
    """A clock that moves only when the poller sleeps."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def poll(api, time: FakeTime, sleep=None):
    return CodeRabbitSource(
        api, api.head, clock=time.clock, sleep=sleep or time.sleep, now=lambda: SINCE
    )()


class TestThePoller:
    def test_a_skipped_head_blocks_without_waiting(self):
        time = FakeTime()
        assert poll(RecordedPullRequest("skipped_by_config"), time).verdict == BLOCKING
        assert time.sleeps == []

    def test_no_activity_falls_through_after_8_minutes(self):
        time, api = FakeTime(), RecordedPullRequest("no_activity")
        outcome = poll(api, time)
        assert not outcome.decided
        assert "no CodeRabbit activity" in outcome.reason and "8 min" in outcome.reason
        assert set(time.sleeps) == {20}
        assert api.calls == 25  # at 0 s, every 20 s, and once more at 480 s

    def test_a_review_still_running_after_20_minutes_is_ignored(self):
        time, api = FakeTime(), RecordedPullRequest("in_progress")
        outcome = poll(api, time)
        assert not outcome.decided  # falls through to the next chain entry
        assert "still reviewing" in outcome.reason and "ignored" in outcome.reason
        assert time.now == 20 * 60

    def test_the_busy_budget_starts_with_the_activity_but_stops_at_the_cap(self):
        time, api = FakeTime(), RecordedPullRequest("no_activity")
        busy = RecordedPullRequest("in_progress")

        def sleep(seconds):
            time.sleep(seconds)
            if time.now >= 7 * 60:
                api.data = busy.data

        outcome = poll(api, time, sleep)
        assert not outcome.decided
        assert time.now == 21 * 60  # 7 + 20 minutes would pass the 21-minute cap

    def test_a_review_arriving_later_decides(self):
        time, api = FakeTime(), RecordedPullRequest("in_progress")
        done = RecordedPullRequest("all_resolved")

        def sleep(seconds):
            time.sleep(seconds)
            if time.now >= 200:
                api.data = done.data

        assert poll(api, time, sleep).verdict == APPROVE
        assert time.now == 200

    def test_no_activity_with_older_open_threads_blocks(self):
        api = RecordedPullRequest("no_activity")
        api.data = dict(
            api.data,
            review_threads=RecordedPullRequest("outdated_major").review_threads(),
        )
        outcome = poll(api, FakeTime())
        assert outcome.verdict == BLOCKING
        assert "no CodeRabbit activity" in outcome.reason

    def test_the_cap_bounds_an_idle_wait_and_fails_closed(self):
        time, api = FakeTime(), RecordedPullRequest("no_activity")
        outcome = CodeRabbitSource(
            api,
            api.head,
            idle=480,
            cap=60,
            clock=time.clock,
            sleep=time.sleep,
            now=lambda: SINCE,
        )()
        assert outcome.verdict == BLOCKING
        assert time.now == 60

    def test_no_sleep_runs_past_the_busy_deadline(self):
        time, api = FakeTime(), RecordedPullRequest("in_progress")
        CodeRabbitSource(
            api,
            api.head,
            busy=50,
            clock=time.clock,
            sleep=time.sleep,
            now=lambda: SINCE,
        )()
        assert time.now == 50

    def test_unreadable_threads_keep_the_gate_blocking(self):
        class Broken(RecordedPullRequest):
            def review_threads(self):
                raise ApiError("HTTP 502")

        outcome = poll(Broken("no_activity"), FakeTime())
        assert outcome.verdict == BLOCKING and "HTTP 502" in outcome.reason

    def test_an_api_error_falls_through_when_no_thread_is_open(self):
        class Broken(RecordedPullRequest):
            def check_runs(self, head):
                raise ApiError("HTTP 502")

        outcome = poll(Broken("no_activity"), FakeTime())
        assert not outcome.decided and "HTTP 502" in outcome.reason

    def test_an_api_error_never_approves_over_a_major_in_a_review_body(self):
        class Broken(RecordedPullRequest):
            def check_runs(self, head):
                raise ApiError("HTTP 502")

        outcome = poll(Broken("outside_diff_major"), FakeTime())
        assert outcome.verdict == BLOCKING
        assert outcome.findings[0].where.endswith("(outside-diff)")

    def test_an_api_error_never_approves_over_an_open_major(self):
        class Broken(RecordedPullRequest):
            def check_runs(self, head):
                raise ApiError("HTTP 502")

        outcome = poll(Broken("outdated_major"), FakeTime())
        assert outcome.verdict == BLOCKING
