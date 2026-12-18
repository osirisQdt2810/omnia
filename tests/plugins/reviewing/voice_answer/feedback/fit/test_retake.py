"""``feedback/fit/retake``: ↻ Try again records a new take inside the panel."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.feedback.fit import Retake
from omnia.plugins.reviewing.voice_answer.feedback.fit.retake import (
    MAX_SECONDS,
    STOP_WATCHDOG_MS,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeRecorder


class _Env:
    def __init__(self, *, busy: bool = False, recorder=None) -> None:
        self.recorder = recorder or FakeRecorder(audio=b"RIFF-again")
        self.timers: list[tuple[int, object]] = []
        self.takes: list[bytes] = []
        self.errors: list[str] = []
        self.retake = Retake(
            self.recorder, lambda ms, cb: self.timers.append((ms, cb)), lambda: busy
        )

    def start(self) -> bool:
        return self.retake.start(self.takes.append, self.errors.append)

    def fire(self, ms: int) -> None:
        for at, callback in list(self.timers):
            if at == ms:
                callback()


def test_press_then_press_again_hands_the_new_take_over():
    env = _Env()
    assert env.start() and env.retake.recording
    env.retake.stop()
    assert env.takes == [b"RIFF-again"] and not env.retake.recording


def test_it_stops_by_itself_at_the_longest_take():
    env = _Env()
    env.start()
    env.fire(MAX_SECONDS * 1000)
    assert env.takes == [b"RIFF-again"]


def test_while_voice_answer_uses_the_microphone_it_waits():
    env = _Env(busy=True)
    assert not env.start()
    assert env.recorder.starts == 0 and "using the microphone" in env.errors[0]


def test_a_microphone_that_cannot_open_says_why():
    recorder = FakeRecorder()
    recorder.fail_start = OSError("no device")
    env = _Env(recorder=recorder)
    assert not env.start()
    assert env.errors == ["Could not open the microphone: no device"]


def test_nothing_recorded_is_an_error_not_a_take():
    env = _Env(recorder=FakeRecorder(audio=b"", error=""))
    env.start()
    env.retake.stop()
    assert env.takes == [] and env.errors == ["Nothing was recorded."]


def test_a_recorder_that_never_answers_is_given_up_on():
    recorder = FakeRecorder()
    recorder.hold = True
    env = _Env(recorder=recorder)
    env.start()
    env.retake.stop()
    env.fire(STOP_WATCHDOG_MS)
    assert env.errors == ["The recording could not be saved."]
    assert not env.retake.recording


def test_a_cancelled_take_is_dropped():
    recorder = FakeRecorder()
    recorder.hold = True
    env = _Env(recorder=recorder)
    env.start()
    env.retake.cancel()
    assert not env.retake.recording and recorder.stops == 1
    env.fire(MAX_SECONDS * 1000)
    assert env.takes == [] and env.errors == []
