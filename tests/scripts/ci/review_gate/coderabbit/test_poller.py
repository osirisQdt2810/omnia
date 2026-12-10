"""Tests for the bounded wait on CodeRabbit (:class:`CodeRabbitPoller`)."""

from __future__ import annotations

from scripts.ci.review_gate.coderabbit.poller import CodeRabbitPoller
from scripts.ci.review_gate.coderabbit.request import FullReviewRequest
from scripts.ci.review_gate.outcome import APPROVE, BLOCKING
from scripts.ci.review_gate.pull_request import ApiError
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
    return CodeRabbitPoller(
        api, api.head, clock=time.clock, sleep=sleep or time.sleep, now=lambda: SINCE
    )()


def requests(api) -> int:
    return sum("@coderabbitai full review" in body for body in api.posted)


class TestThePoller:
    def test_a_review_already_there_returns_at_once_without_asking(self):
        time, api = FakeTime(), RecordedPullRequest("full_review_minor")
        assert poll(api, time).verdict == BLOCKING
        assert (time.sleeps, api.posted) == ([], [])

    def test_nothing_in_20_minutes_falls_through(self):
        time, api = FakeTime(), RecordedPullRequest("timeout")
        outcome = poll(api, time)
        assert not outcome.decided
        assert "within 20 min" in outcome.reason
        assert set(time.sleeps) == {30}
        assert api.calls == 41  # at 0 s, every 30 s, and once more at 1200 s

    def test_a_first_head_is_asked_for_only_after_the_grace(self):
        # CodeRabbit reviews a new PR on its own: ask only if it has not after 5 minutes.
        time, api = FakeTime(), RecordedPullRequest("timeout")
        asked_at = []

        def sleep(seconds):
            if api.posted and not asked_at:
                asked_at.append(time.now)
            time.sleep(seconds)

        poll(api, time, sleep)
        assert asked_at == [FullReviewRequest.GRACE]
        assert requests(api) == 1

    def test_a_later_head_is_asked_for_at_once_and_only_once(self):
        # CodeRabbit reviewed an older commit: the new head gets no review unless asked.
        time, api = FakeTime(), RecordedPullRequest("older_commit")
        arrived = RecordedPullRequest("clean_full_review")

        def sleep(seconds):
            assert requests(api) == 1  # asked on the first read
            time.sleep(seconds)
            if time.now >= 180:
                api.data = arrived.data

        outcome = poll(api, time, sleep)
        assert outcome.verdict == APPROVE
        assert requests(api) == 1

    def test_a_second_run_on_the_same_head_does_not_ask_again(self):
        api = RecordedPullRequest("older_commit")
        api.posted.append(FullReviewRequest(api.head).body())
        poll(api, FakeTime())
        assert requests(api) == 1

    def test_an_api_error_falls_through(self):
        class Broken(RecordedPullRequest):
            def reviews(self):
                raise ApiError("HTTP 502")

        outcome = poll(Broken("timeout"), FakeTime())
        assert not outcome.decided
        assert "HTTP 502" in outcome.reason
