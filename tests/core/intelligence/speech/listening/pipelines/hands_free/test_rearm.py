"""When a hands-free listen may open again: at most so many times, never after the idle limit."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.pipelines.hands_free import Rearm


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


class TestTheIdleLimit:
    def test_it_expires_once_no_speech_was_heard_for_the_limit(self):
        clock = _Clock()
        rearm = Rearm(clock=clock)

        clock.now += 299
        assert not rearm.idle(300_000)
        assert rearm.again(300_000)
        clock.now += 1
        assert rearm.idle(300_000)
        assert not rearm.again(300_000)

    def test_speech_starts_the_wait_again(self):
        clock = _Clock()
        rearm = Rearm(clock=clock)
        clock.now += 299

        rearm.heard()
        clock.now += 299

        assert not rearm.idle(300_000)


class TestTheCount:
    def test_it_listens_again_at_most_so_many_times(self):
        rearm = Rearm(times=2)

        assert [rearm.again() for _ in range(3)] == [True, True, False]

    def test_a_reset_clears_the_count(self):
        rearm = Rearm(times=1)
        rearm.again()

        rearm.reset()

        assert rearm.again()

    def test_without_limits_it_always_listens_again(self):
        rearm = Rearm()

        assert all(rearm.again() for _ in range(50))
