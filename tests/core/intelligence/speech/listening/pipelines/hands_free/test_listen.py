"""One hands-free listen: the detector's events routed by phase, two clocks as backstops."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from omnia.core.intelligence.speech.listening.endpointing import (
    NO_AUDIO_MS,
    Endpointing,
)
from omnia.core.intelligence.speech.listening.pipelines.hands_free import (
    IDLE,
    LISTEN_GRACE_MS,
    LISTENING,
    SPEAKING,
    HandsFreePipeline,
    TurnHooks,
)
from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    PAUSED,
    READY,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnEvent,
)

WATCHDOG_MS = 6000 + LISTEN_GRACE_MS
BACKSTOP_MS = 6000 + 60_000 + LISTEN_GRACE_MS


class _Listener:
    def __init__(self) -> None:
        self.received_ms = 0
        self.stops = 0
        self.fail: Exception | None = None
        self.on_event: Any = None
        self.on_error: Any = None

    def start(self, _endpointing, on_event, on_error) -> None:
        if self.fail is not None:
            raise self.fail
        self.on_event, self.on_error = on_event, on_error

    def stop(self) -> None:
        self.stops += 1


class _Rig:
    def __init__(self, **listen: Any) -> None:
        self.listener = _Listener()
        self.timers: list[tuple[int, Any]] = []
        self.calls: list[tuple[str, Any]] = []
        self.pipeline = HandsFreePipeline(
            self.listener, lambda ms, cb: self.timers.append((ms, cb))
        )
        self.hooks = TurnHooks(
            on_speech=lambda event: self.calls.append(("speech", event.at_ms)),
            on_end=lambda: self.calls.append(("end", None)),
            on_nothing=lambda: self.calls.append(("nothing", None)),
            on_lost=lambda why: self.calls.append(("lost", str(why))),
            on_ready=lambda event: self.calls.append(("ready", event.at_ms)),
        )
        self.pipeline.listen(Endpointing(), self.hooks, **listen)

    def emit(self, kind: str, at_ms: int = 0) -> None:
        self.listener.received_ms = max(self.listener.received_ms, at_ms or 20)
        self.listener.on_event(TurnEvent(kind, at_ms))

    def fire(self, ms: int) -> None:
        for delay, callback in list(self.timers):
            if delay == ms:
                callback()


class TestTheEvents:
    def test_speech_then_a_pause_is_speech_then_the_end(self):
        rig = _Rig()

        rig.emit(SPEECH_STARTED, 400)
        assert rig.pipeline.phase == SPEAKING
        rig.emit(TURN_ENDED, 2000)

        assert rig.calls == [("speech", 400), ("end", None)]

    def test_nothing_said_is_nothing(self):
        rig = _Rig()

        rig.emit(NO_SPEECH, 6000)

        assert rig.calls == [("nothing", None)]

    def test_a_cancelled_listen_reports_nothing_late(self):
        rig = _Rig()
        on_event = rig.listener.on_event

        rig.pipeline.cancel()
        on_event(TurnEvent(SPEECH_STARTED, 400))
        for ms, _ in rig.timers:
            rig.fire(ms)

        assert rig.calls == [] and rig.pipeline.phase == IDLE
        assert rig.listener.stops == 1


class TestALostStream:
    def test_lost_before_speech_is_lost(self):
        rig = _Rig()

        rig.listener.on_error(RuntimeError("stopped"))

        assert rig.calls == [("lost", "stopped")]

    def test_lost_during_speech_ends_the_turn(self):
        rig = _Rig()
        rig.emit(SPEECH_STARTED, 400)

        rig.listener.on_error(RuntimeError("stopped"))

        assert rig.calls[-1] == ("end", None)


class TestTheClocks:
    def test_no_audio_early_is_lost_when_checked(self):
        rig = _Rig()

        rig.fire(NO_AUDIO_MS)

        assert rig.calls == [("lost", "no audio arrived")]

    def test_no_early_check_unless_asked(self):
        rig = _Rig(check_input=False)

        assert NO_AUDIO_MS not in [ms for ms, _ in rig.timers]

    @pytest.mark.parametrize(
        ("deaf_is_lost", "expected"),
        [(True, ("lost", "no audio by the start timeout")), (False, ("nothing", None))],
    )
    def test_undecided_at_the_start_timeout(self, deaf_is_lost, expected):
        rig = _Rig(deaf_is_lost=deaf_is_lost)

        rig.fire(WATCHDOG_MS)

        assert rig.calls == [expected]

    def test_undecided_with_audio_is_nothing_said(self):
        rig = _Rig()
        rig.listener.received_ms = 5000

        rig.fire(WATCHDOG_MS)

        assert rig.calls == [("nothing", None)]

    def test_the_backstop_ends_a_turn_that_never_ended(self):
        rig = _Rig()
        rig.emit(SPEECH_STARTED, 400)

        rig.fire(BACKSTOP_MS)

        assert rig.calls[-1] == ("end", None)

    def test_a_live_input_that_will_not_open_raises_and_leaves_nothing_open(self):
        rig = _Rig()
        rig.listener.fail = OSError("no microphone")

        with pytest.raises(OSError):
            rig.pipeline.listen(Endpointing(), rig.hooks)

        assert rig.pipeline.phase == IDLE


def test_listening_is_the_phase_while_no_speech_yet():
    assert _Rig().pipeline.phase == LISTENING


class _MeteredListener(_Listener):
    def __init__(self) -> None:
        super().__init__()
        self.on_meter: Any = None
        self.on_audio: Any = None

    def start(
        self, _endpointing, on_event, on_error, on_meter=None, on_audio=None
    ) -> None:
        super().start(_endpointing, on_event, on_error)
        self.on_meter = on_meter
        self.on_audio = on_audio


def test_the_audio_goes_straight_to_whoever_asked_for_it():
    """ADR-120: live speech-to-text gets the listener's chunks, untouched by the take."""
    listener = _MeteredListener()
    pipeline = HandsFreePipeline(listener, lambda _ms, _cb: None)
    hooks = TurnHooks(lambda _e: None, lambda: None, lambda: None, lambda _w: None)
    heard: list = []

    pipeline.listen(
        Endpointing(), hooks, on_audio=lambda chunk, pcm: heard.append(chunk)
    )
    listener.on_audio(b"\x00\x01", "pcm")

    assert heard == [b"\x00\x01"] and listener.on_meter is None


class TestTheMeter:
    """ADR-117: a surface that draws a meter gets the readings while nothing is said yet."""

    @staticmethod
    def _rig() -> tuple[HandsFreePipeline, _MeteredListener, list[Any]]:
        listener = _MeteredListener()
        readings: list[Any] = []
        pipeline = HandsFreePipeline(listener, lambda _ms, _cb: None)
        hooks = TurnHooks(
            on_speech=lambda _event: None,
            on_end=lambda: None,
            on_nothing=lambda: None,
            on_lost=lambda _why: None,
            on_meter=readings.append,
        )
        pipeline.listen(Endpointing(), hooks)
        return pipeline, listener, readings

    def test_readings_reach_the_surface_while_it_listens(self):
        _pipeline, listener, readings = self._rig()

        listener.on_meter("reading")

        assert readings == ["reading"]

    def test_none_once_speech_started_or_after_a_cancel(self):
        pipeline, listener, readings = self._rig()
        on_meter = listener.on_meter

        listener.on_event(TurnEvent(SPEECH_STARTED, 400))
        on_meter("speaking")
        pipeline.cancel()
        on_meter("late")

        assert readings == []

    def test_a_surface_without_a_meter_starts_the_listener_as_before(self):
        rig = _Rig()

        assert rig.listener.on_event is not None  # started with three arguments only


class _Interim:
    """An interim pass: armed or not, and what the listen asked of it."""

    def __init__(self, armed: bool = True) -> None:
        self.armed = armed
        self.pauses = 0
        self.disarms = 0

    def endpointing(self, endpointing: Endpointing) -> Endpointing:
        return replace(endpointing, pause_ms=300)

    def hear(self, chunk, pcm) -> None:
        """Where the chunks go."""

    def paused(self) -> None:
        self.pauses += 1

    def disarm(self) -> None:
        self.disarms += 1
        self.armed = False


class _AudioListener(_Listener):
    """A listener that takes the audio callback too."""

    def start(self, endpointing, on_event, on_error, on_audio=None) -> None:
        super().start(endpointing, on_event, on_error)
        self.endpointing, self.on_audio = endpointing, on_audio


class TestAnInterimPass:
    def _listen(self, interim: _Interim) -> tuple[HandsFreePipeline, _AudioListener]:
        listener = _AudioListener()
        pipeline = HandsFreePipeline(listener, lambda _ms, _cb: None)
        hooks = TurnHooks(
            on_speech=lambda _e: None,
            on_end=lambda: None,
            on_nothing=lambda: None,
            on_lost=lambda _why: None,
        )
        pipeline.listen(Endpointing(), hooks, interim=interim)
        return pipeline, listener

    def test_an_armed_one_asks_for_pauses_and_takes_the_audio(self):
        interim = _Interim()

        _pipeline, listener = self._listen(interim)

        assert listener.endpointing.pause_ms == 300
        assert listener.on_audio == interim.hear

    def test_a_pause_while_speaking_is_heard_one_before_speech_is_not(self):
        interim = _Interim()
        _pipeline, listener = self._listen(interim)

        listener.on_event(TurnEvent(PAUSED, 200))
        listener.on_event(TurnEvent(SPEECH_STARTED, 300))
        listener.on_event(TurnEvent(PAUSED, 900))

        assert interim.pauses == 1

    def test_closing_the_listen_disarms_it(self):
        interim = _Interim()
        pipeline, _listener = self._listen(interim)

        pipeline.cancel()
        pipeline.cancel()

        assert interim.disarms == 1

    def test_one_not_armed_changes_nothing(self):
        interim = _Interim(armed=False)

        pipeline, listener = self._listen(interim)
        listener.on_event(TurnEvent(SPEECH_STARTED, 300))
        listener.on_event(TurnEvent(PAUSED, 900))
        pipeline.cancel()

        assert listener.endpointing.pause_ms == 0 and listener.on_audio is None
        assert (interim.pauses, interim.disarms) == (0, 0)


class TestReady:
    def test_it_is_reported_while_no_speech_has_started(self):
        rig = _Rig()

        rig.emit(READY, 300)
        rig.emit(SPEECH_STARTED, 500)
        rig.emit(READY, 600)

        assert rig.calls == [("ready", 300), ("speech", 500)]

    def test_a_surface_that_does_not_ask_hears_nothing_of_it(self):
        rig = _Rig()
        rig.pipeline.listen(Endpointing(), replace(rig.hooks, on_ready=None))

        rig.emit(READY, 300)

        assert rig.calls == []
