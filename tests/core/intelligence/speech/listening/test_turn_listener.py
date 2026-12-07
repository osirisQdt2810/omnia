"""The live microphone endpointed off the main thread, its events posted back."""

from __future__ import annotations

import queue
import threading

import pytest

from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.turn_detector import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.core.intelligence.speech.listening.turn_listener import TurnListener
from tests.core.intelligence.speech.listening.synthetic import noise, tone
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeLiveInput

ROOM = -60.0
VOICE = -22.0
#: A whole turn: quiet, an answer with a pause in it, then a long silence.
TURN = [
    noise(500, ROOM),
    tone(900, VOICE),
    noise(500, ROOM, seed=3),
    tone(600, VOICE),
    noise(1500, ROOM, seed=4),
]


class _Rig:
    """A listener whose worker and main-thread posts a test runs by hand."""

    def __init__(self) -> None:
        self.mic = FakeLiveInput()
        self.works: list = []
        self.posted: list = []
        self.listener = TurnListener(
            self.mic, post=self.posted.append, spawn=self.works.append
        )
        self.events: list = []
        self.errors: list = []

    def start(self) -> None:
        self.listener.start(Endpointing(), self.events.append, self.errors.append)

    def say(self, chunks: list[bytes]) -> None:
        for chunk in chunks:
            self.mic.send(chunk)

    def run_worker(self, index: int = -1) -> None:
        self.works[index]()

    def run_posted(self) -> None:
        pending, self.posted[:] = list(self.posted), []
        for callback in pending:
            callback()


class TestATurn:
    def test_the_audio_is_measured_by_the_worker_and_the_events_posted_back(self):
        rig = _Rig()
        rig.start()
        rig.say(TURN)

        rig.run_worker()
        # Measured on the worker: nothing reached the controller until the main thread ran it.
        assert rig.events == [] and len(rig.posted) == 2

        rig.run_posted()
        assert [event.kind for event in rig.events] == [SPEECH_STARTED, TURN_ENDED]

    def test_the_worker_ends_with_the_turn(self):
        rig = _Rig()
        rig.start()
        rig.say([*TURN, tone(1000, VOICE)])  # audio still arriving after the turn ended

        rig.run_worker()
        rig.run_posted()

        assert [event.kind for event in rig.events] == [SPEECH_STARTED, TURN_ENDED]
        assert rig.listener.heard_ms == rig.events[-1].at_ms

    def test_silence_only_is_posted_as_no_speech(self):
        rig = _Rig()
        rig.start()
        rig.say([noise(7000, ROOM)])

        rig.run_worker()
        rig.run_posted()

        assert [event.kind for event in rig.events] == [NO_SPEECH]

    def test_chunks_are_measured_in_the_format_the_microphone_opened_with(self):
        from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat

        stereo = PcmFormat(48000, 2)
        rig = _Rig()
        rig.mic.pcm = stereo
        rig.start()
        rig.say([noise(500, ROOM, pcm=stereo), tone(900, VOICE, pcm=stereo)])
        rig.listener.stop()

        rig.run_worker()
        rig.run_posted()

        assert [event.kind for event in rig.events] == [SPEECH_STARTED]


class TestStopping:
    def test_stop_closes_the_microphone_and_ends_the_worker(self):
        rig = _Rig()
        rig.start()

        rig.listener.stop()
        rig.run_worker()  # returns at once: nothing was said, nothing is posted

        assert (rig.mic.stops, rig.listener.listening) == (1, False)
        assert rig.posted == []

    def test_stopping_twice_is_harmless(self):
        rig = _Rig()
        rig.start()

        rig.listener.stop()
        rig.listener.stop()

        assert rig.mic.stops == 1

    def test_a_new_listen_never_hears_the_previous_ones_audio(self):
        rig = _Rig()
        rig.start()
        rig.start()  # the first one is closed first
        rig.say(TURN)

        rig.run_worker(0)
        assert rig.posted == []

        rig.run_worker(1)
        assert len(rig.posted) == 2

    def test_a_microphone_that_cannot_open_leaves_nothing_open(self):
        rig = _Rig()
        rig.mic.fail_start = OSError("no microphone is connected")

        with pytest.raises(OSError):
            rig.start()

        assert rig.listener.listening is False and rig.works == []


class TestFailures:
    def test_a_failure_in_the_worker_is_posted_to_the_main_thread(self):
        class _Broken:
            def feed(self, _chunk):
                raise ValueError("odd frame")

        rig = _Rig()
        rig.start()
        rig.listener._session.levels = _Broken()
        rig.say([b"\x00\x01"])

        rig.run_worker()
        assert rig.errors == []

        rig.run_posted()
        assert [str(error) for error in rig.errors] == ["odd frame"]


class TestOnARealThread:
    def test_the_detector_never_runs_on_the_main_thread(self):
        posted: queue.SimpleQueue = queue.SimpleQueue()
        mic = FakeLiveInput()
        listener = TurnListener(
            mic, post=lambda cb: posted.put((threading.current_thread(), cb))
        )
        events: list = []
        listener.start(Endpointing(), events.append, events.append)

        for chunk in TURN:
            mic.send(chunk)
        thread, first = posted.get(timeout=10)
        _thread, second = posted.get(timeout=10)
        first()
        second()

        assert thread is not threading.main_thread()
        assert thread.daemon
        assert [event.kind for event in events] == [SPEECH_STARTED, TURN_ENDED]
