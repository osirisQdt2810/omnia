"""The take so far heard at its short pauses: only on a fast model, one at a time, the whole
take as a WAV, and only an accepted result ends it."""

from __future__ import annotations

from typing import Any

from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.pipelines.hands_free import (
    FAST_TRANSCRIPTION_S,
    SHORT_PAUSE_MS,
    InterimPass,
    TranscriptionSpeed,
)
from tests.core.intelligence.speech.listening.synthetic import MONO_16K, tone

MODEL = TranscriptionSpeed.model_of({"provider": "custom:home", "model": "small"})


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


class _Background:
    """Runs each op when the test says, its result back as the main thread would get it."""

    def __init__(self) -> None:
        self.pending: list[tuple[Any, Any, Any]] = []

    def __call__(self, op, on_done, on_failed) -> None:
        self.pending.append((op, on_done, on_failed))

    def run(self) -> None:
        pending, self.pending = self.pending, []
        for op, on_done, on_failed in pending:
            try:
                result = op()
            except Exception as exc:
                on_failed(exc)
            else:
                on_done(result)


class _Rig:
    def __init__(self, *, seconds: float | None = 0.2) -> None:
        self.clock = _Clock()
        self.speed = TranscriptionSpeed(self.clock)
        if seconds is not None:
            self.speed.record(MODEL, seconds)
        self.background = _Background()
        self.interim = InterimPass(self.background, self.speed)
        #: The audio each interim transcription was handed.
        self.heard: list[bytes] = []
        self.texts = ["nail"]
        self.accepted: list[str] = []

    def arm(self) -> bool:
        return self.interim.arm(
            MODEL,
            self._transcribe,
            lambda text: text == "nailbrush",
            self.accepted.append,
        )

    def _transcribe(self, audio: bytes):
        self.heard.append(audio)
        return lambda: self.texts.pop(0)

    def speak(self, ms: int = 400) -> None:
        self.interim.hear(tone(ms, -20.0), MONO_16K)


class TestWhenItRuns:
    def test_a_fast_model_arms_it(self):
        rig = _Rig()

        assert rig.arm() and rig.interim.armed

    def test_a_slow_model_never_does(self):
        rig = _Rig(seconds=FAST_TRANSCRIPTION_S + 1.5)

        assert not rig.arm()
        rig.speak()
        rig.interim.paused()

        assert rig.heard == [] and rig.background.pending == []

    def test_a_model_never_timed_is_not_known_to_be_fast(self):
        rig = _Rig(seconds=None)

        assert not rig.arm()

    def test_a_slow_pass_of_its_own_stops_the_next_take_being_armed(self):
        rig = _Rig()
        rig.arm()
        rig.speak()

        def slow(_audio: bytes):
            def op() -> str:
                rig.clock.now += 2.0  # this pass took two seconds
                return "nail"

            return op

        rig.interim.arm(MODEL, slow, lambda _r: False, rig.accepted.append)
        rig.speak()
        rig.interim.paused()
        rig.background.run()

        assert not rig.arm()

    def test_timed_records_how_long_a_transcription_took(self):
        clock = _Clock()
        speed = TranscriptionSpeed(clock)

        def slow() -> str:
            clock.now += 1.2
            return "heard"

        assert speed.timed(MODEL, slow)() == "heard"
        assert not speed.fast(MODEL)


class TestAShortPause:
    def test_the_whole_take_so_far_is_transcribed_as_a_wav(self):
        rig = _Rig()
        rig.arm()
        rig.speak(400)
        rig.speak(300)

        rig.interim.paused()

        (audio,) = rig.heard
        assert audio.startswith(b"RIFF") and audio == rig.interim.recording()
        assert len(audio) - 44 == (400 + 300) * 16 * 2  # 16 kHz mono, 16-bit

    def test_an_accepted_result_ends_the_take(self):
        rig = _Rig()
        rig.texts = ["nailbrush"]
        rig.arm()
        rig.speak()

        rig.interim.paused()
        rig.background.run()

        assert rig.accepted == ["nailbrush"]

    def test_any_other_result_changes_nothing(self):
        rig = _Rig()
        rig.arm()
        rig.speak()

        rig.interim.paused()
        rig.background.run()

        assert rig.accepted == [] and rig.interim.armed

    def test_one_at_a_time_a_pause_while_one_runs_is_skipped(self):
        rig = _Rig()
        rig.texts = ["nail", "nailbrush"]
        rig.arm()
        rig.speak()

        rig.interim.paused()
        rig.speak()
        rig.interim.paused()  # the first still runs
        assert len(rig.heard) == 1

        rig.background.run()
        rig.interim.paused()  # free again: heard

        assert len(rig.heard) == 2

    def test_nothing_kept_yet_is_nothing_to_hear(self):
        rig = _Rig()
        rig.arm()

        rig.interim.paused()

        assert rig.heard == []

    def test_a_late_result_of_a_take_already_over_is_dropped(self):
        rig = _Rig()
        rig.texts = ["nailbrush"]
        rig.arm()
        rig.speak()
        rig.interim.paused()

        rig.interim.disarm()
        rig.background.run()

        assert rig.accepted == [] and not rig.interim.armed

    def test_a_failed_pass_leaves_the_take_and_frees_the_next(self):
        rig = _Rig()
        rig.arm()
        rig.speak()
        rig.texts = []  # popping nothing: the transcription raises

        rig.interim.paused()
        rig.background.run()
        rig.texts = ["nailbrush"]
        rig.interim.paused()
        rig.background.run()

        assert rig.accepted == ["nailbrush"]

    def test_a_provider_that_cannot_be_built_costs_the_pass_only(self):
        rig = _Rig()

        def broken(_audio: bytes):
            raise ValueError("no such endpoint")

        rig.interim.arm(MODEL, broken, lambda _r: True, rig.accepted.append)
        rig.speak()

        rig.interim.paused()

        assert rig.background.pending == [] and rig.interim.armed

    def test_a_disarmed_pass_hears_nothing(self):
        rig = _Rig()
        rig.arm()
        rig.interim.disarm()

        rig.speak()
        rig.interim.paused()

        assert rig.heard == [] and rig.interim.recording() == b""


class TestItsEndpointing:
    def test_it_asks_for_a_short_pause(self):
        rig = _Rig()

        assert rig.interim.endpointing(Endpointing()).pause_ms == SHORT_PAUSE_MS
