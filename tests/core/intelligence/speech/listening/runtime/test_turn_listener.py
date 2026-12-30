"""The live microphone endpointed off the main thread, its events posted back."""

from __future__ import annotations

import queue
import threading

import pytest

from omnia.core.intelligence.speech.listening.endpointing import (
    NEURAL,
    ROBUST,
    Endpointing,
    NoiseHandling,
)
from omnia.core.intelligence.speech.listening.runtime.turn_listener import (
    InputLost,
    SilentInput,
    TurnListener,
)
from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    READY,
    SPEECH_STARTED,
    TURN_ENDED,
)
from tests.core.intelligence.speech.listening.activity.neural.fakes import FakeDetector
from tests.core.intelligence.speech.listening.synthetic import (
    STEREO_48K_FLOAT,
    noise,
    silence,
    tone,
)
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

    def __init__(self, pcm=None) -> None:
        self.mic = FakeLiveInput(pcm)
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
        assert rig.events == [] and len(rig.posted) == 3

        rig.run_posted()
        assert [event.kind for event in rig.events] == [
            READY,
            SPEECH_STARTED,
            TURN_ENDED,
        ]

    def test_the_worker_ends_with_the_turn(self):
        rig = _Rig()
        rig.start()
        rig.say([*TURN, tone(1000, VOICE)])  # audio still arriving after the turn ended

        rig.run_worker()
        rig.run_posted()

        assert [event.kind for event in rig.events] == [
            READY,
            SPEECH_STARTED,
            TURN_ENDED,
        ]
        assert rig.listener.heard_ms == rig.events[-1].at_ms

    def test_silence_only_is_posted_as_no_speech(self):
        rig = _Rig()
        rig.start()
        rig.say([noise(7000, ROOM)])

        rig.run_worker()
        rig.run_posted()

        assert [event.kind for event in rig.events] == [READY, NO_SPEECH]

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

        assert [event.kind for event in rig.events] == [READY, SPEECH_STARTED]


class TestReady:
    """ADR-141: a listen says when a word would be heard, never before."""

    def _ready_at(self, chunks) -> list[int]:
        rig = _Rig()
        rig.start()
        rig.say(chunks)
        rig.listener.stop()
        rig.run_worker()
        rig.run_posted()
        return [event.at_ms for event in rig.events if event.kind == READY]

    def test_once_the_room_is_measured(self):
        assert self._ready_at([noise(200, ROOM)]) == []
        assert self._ready_at([noise(900, ROOM)]) == [Endpointing().calibration_ms]

    def test_the_zeros_a_headset_sends_first_do_not_count_as_the_room(self):
        assert self._ready_at([silence(1200)]) == []
        assert self._ready_at([silence(1200), noise(900, ROOM)]) == [
            1200 + Endpointing().calibration_ms
        ]

    def test_no_meter_reading_comes_before_it(self):
        rig, posted = _Rig(), []
        rig.listener.start(
            Endpointing(),
            lambda event: posted.append(event.kind),
            rig.errors.append,
            lambda _reading: posted.append("meter"),
        )
        rig.say([silence(1200), noise(2000, ROOM)])
        rig.listener.stop()
        rig.run_worker()
        rig.run_posted()

        assert posted[0] == READY and "meter" in posted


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
        assert len(rig.posted) == 3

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
        rig.listener._session.frames = _Broken()
        rig.say([b"\x00\x01"])

        rig.run_worker()
        assert rig.errors == []

        rig.run_posted()
        assert [str(error) for error in rig.errors] == ["odd frame"]


class TestAStreamItCannotTrust:
    """ADR-099: a dead stream is reported as lost, never as a quiet room."""

    def test_digital_silence_is_input_lost_not_no_speech(self):
        rig = _Rig()
        rig.start()
        rig.say([silence(1200), silence(6000)])

        rig.run_worker()
        rig.run_posted()

        assert [type(error) for error in rig.errors] == [SilentInput]
        assert isinstance(rig.errors[0], InputLost)
        assert rig.events == []

    def test_silence_names_the_microphone_it_came_from(self):
        rig = _Rig()
        rig.mic.device_name = "BT Headset"
        rig.start()
        rig.say([silence(3000)])

        rig.run_worker()
        rig.run_posted()

        assert rig.errors[0].device == "BT Headset"
        assert rig.listener.summary()["device"] == "BT Headset"

    def test_a_headsets_switch_to_call_mode_is_waited_through(self):
        # ~1.2 s of zeros before its first sound: not a dead stream (ADR-117).
        rig = _Rig()
        rig.start()
        rig.say([silence(1200), *TURN])

        rig.run_worker()
        rig.run_posted()

        assert rig.errors == []
        assert [event.kind for event in rig.events] == [
            READY,
            SPEECH_STARTED,
            TURN_ENDED,
        ]

    def test_a_quiet_room_is_no_speech_and_not_input_lost(self):
        rig = _Rig()
        rig.start()
        rig.say([noise(7000, -70.0)])

        rig.run_worker()
        rig.run_posted()

        assert [event.kind for event in rig.events] == [READY, NO_SPEECH]
        assert rig.errors == []

    def test_silence_then_sound_before_the_limit_is_a_live_stream(self):
        rig = _Rig()
        rig.start()
        rig.say([silence(600), *TURN])

        rig.run_worker()
        rig.run_posted()

        assert [event.kind for event in rig.events] == [
            READY,
            SPEECH_STARTED,
            TURN_ENDED,
        ]
        assert rig.errors == []

    def test_a_48k_float_stereo_answer_is_heard(self):
        pcm = STEREO_48K_FLOAT
        rig = _Rig(pcm)
        rig.start()
        rig.say(
            [
                noise(500, ROOM, pcm=pcm),
                tone(900, VOICE, pcm=pcm),
                noise(1500, ROOM, pcm=pcm, seed=4),
            ]
        )

        rig.run_worker()
        rig.run_posted()

        assert [event.kind for event in rig.events] == [
            READY,
            SPEECH_STARTED,
            TURN_ENDED,
        ]

    def test_the_microphone_stopping_is_input_lost(self):
        rig = _Rig()
        rig.start()

        rig.mic.stop_with("IOError")

        assert [type(error) for error in rig.errors] == [InputLost]
        assert "IOError" in str(rig.errors[0])

    def test_a_stop_of_an_earlier_listen_is_ignored(self):
        rig = _Rig()
        rig.start()
        stale = rig.mic._on_stopped
        rig.start()

        stale("IOError")

        assert rig.errors == []

    def test_summary_says_the_format_and_levels(self):
        rig = _Rig()
        assert rig.listener.summary() == {}
        rig.start()
        rig.say(TURN)
        rig.run_worker()
        rig.listener.stop()

        summary = rig.listener.summary()

        assert set(summary) == {
            "device",
            "format",
            "heard_ms",
            "chunks",
            "peak_db",
            "floor_db",
            "start_db",
        }
        assert summary["chunks"] == len(TURN) and summary["heard_ms"] > 0
        assert summary["peak_db"] > summary["floor_db"]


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
        first()
        for _ in range(2):
            posted.get(timeout=10)[1]()

        assert thread is not threading.main_thread()
        assert thread.daemon
        assert [event.kind for event in events] == [READY, SPEECH_STARTED, TURN_ENDED]


class TestTheMeter:
    def test_readings_are_posted_while_it_listens_when_asked_for(self):
        rig = _Rig()
        readings: list = []
        rig.listener.start(
            Endpointing(), rig.events.append, rig.errors.append, readings.append
        )
        rig.say(TURN)

        rig.run_worker()
        rig.run_posted()

        assert len(readings) >= 5
        assert max(reading.level_db for reading in readings) > -30.0

    def test_none_without_a_meter(self):
        rig = _Rig()
        rig.start()
        rig.say(TURN)

        rig.run_worker()

        assert len(rig.posted) == 3  # the three events only


class TestTheAudio:
    """ADR-120: whoever asks gets each chunk with its format, on the worker thread."""

    def test_each_chunk_reaches_on_audio_with_the_microphone_s_format(self):
        rig = _Rig()
        chunks: list = []
        rig.listener.start(
            Endpointing(),
            rig.events.append,
            rig.errors.append,
            on_audio=lambda chunk, pcm: chunks.append((len(chunk), pcm)),
        )
        rig.say(TURN)

        rig.run_worker()

        assert len(chunks) == len(TURN)
        assert chunks[0][1] == rig.mic.pcm and chunks[0][0] == len(TURN[0])


class _Source:
    """An owner's :class:`SpeechSource`, with the model a test gives it."""

    def __init__(self, detector) -> None:
        self._detector = detector
        self.asked: list = []
        self.why: list[str] = []

    def detector(self, noise_handling):
        self.asked.append(noise_handling.vad_model)
        return self._detector

    def fell_back(self, reason: str) -> None:
        self.why.append(reason)


class TestTheAiMode:
    def _listen(self, detector, mode=NEURAL) -> tuple[_Rig, _Source]:
        rig, source = _Rig(), _Source(detector)
        rig.listener = TurnListener(
            rig.mic, post=rig.posted.append, spawn=rig.works.append, speech=source
        )
        rig.listener.start(
            Endpointing(noise=NoiseHandling(mode=mode, vad_model="m")),
            rig.events.append,
            rig.errors.append,
        )
        rig.say(TURN)
        rig.run_worker()
        rig.run_posted()
        return rig, source

    def test_the_model_of_the_listens_settings_judges_it_and_is_let_go(self):
        # Of TURN's 32 ms windows, the voice's: the model takes the room for no speech.
        detector = FakeDetector(lambda n: 0.9 if 15 <= n < 44 else 0.1)

        rig, source = self._listen(detector)

        assert source.asked == ["m"] and source.why == []
        assert [e.kind for e in rig.events][:2] == [READY, SPEECH_STARTED]
        assert detector.tracks[0].closed

    def test_audio_waiting_for_a_loading_model_is_received_though_not_yet_judged(self):
        class _Loading(FakeDetector):
            def listen(self, sample_rate):
                track = super().listen(sample_rate)
                track.ready = False
                return track

        rig = _Rig()
        rig.listener = TurnListener(
            rig.mic,
            post=rig.posted.append,
            spawn=rig.works.append,
            speech=_Source(_Loading()),
        )
        clocks: list[tuple[int, int]] = []
        rig.listener.start(
            Endpointing(noise=NoiseHandling(mode=NEURAL, vad_model="m")),
            rig.events.append,
            rig.errors.append,
            on_audio=lambda *_a: clocks.append(
                (rig.listener.received_ms, rig.listener.heard_ms)
            ),
        )
        rig.say([noise(500, ROOM), tone(900, VOICE)])

        works = threading.Thread(target=rig.run_worker, daemon=True)
        works.start()
        while len(clocks) < 2 and works.is_alive():
            works.join(0.01)
        rig.listener.stop()
        works.join(5)

        # The microphone works, so the clock must not take it for a deaf one.
        assert clocks == [(0, 0), (500, 0)]
        assert rig.listener.received_ms == 0

    def test_a_broken_model_costs_no_word_and_is_told_once(self):
        class _Broken(FakeDetector):
            def listen(self, sample_rate):
                track = super().listen(sample_rate)
                track.broken = "it is off"
                return track

        rig, source = self._listen(_Broken())

        assert source.why == ["it is off"]
        assert [e.kind for e in rig.events] == [READY, SPEECH_STARTED, TURN_ENDED]

    def test_another_mode_asks_for_no_model(self):
        _, source = self._listen(FakeDetector(), mode=ROBUST)

        assert source.asked == []
