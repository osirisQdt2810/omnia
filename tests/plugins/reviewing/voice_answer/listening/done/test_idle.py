"""When listening for "done" has heard no speech for the idle limit."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.done import IdleWatch


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


class TestTheIdleLimit:
    def test_it_expires_once_no_speech_was_heard_for_the_limit(self):
        clock = _Clock()
        watch = IdleWatch(clock)

        clock.now += 299
        assert not watch.expired(300_000)
        clock.now += 1
        assert watch.expired(300_000)

    def test_speech_starts_the_wait_again(self):
        clock = _Clock()
        watch = IdleWatch(clock)
        clock.now += 299

        watch.heard()
        clock.now += 299

        assert not watch.expired(300_000)
