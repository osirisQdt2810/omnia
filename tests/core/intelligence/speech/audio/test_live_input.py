"""The live microphone opens the device's own format and says when Qt stops it (ADR-099).

Qt is faked: a fake ``PyQt6.QtMultimedia`` module stands in for the device, its formats and
the audio source, so the choice of format and the stop report are read headless.
"""

from __future__ import annotations

import enum
import sys
import types

import pytest

from omnia.core.intelligence.speech.audio.live_input import LiveMicInput
from omnia.core.intelligence.speech.audio.pcm_format import FLOAT32, INT16, PcmFormat
from omnia.core.system import anki_compat


class _SampleFormat(enum.Enum):
    Int16 = 1
    Float = 2


class _Format:
    SampleFormat = _SampleFormat

    def __init__(
        self, rate: int = 48000, channels: int = 2, sample=_SampleFormat.Float
    ):
        self.rate, self.channels, self.sample = rate, channels, sample
        self.rate_set = False

    def setSampleFormat(self, sample) -> None:
        self.sample = sample

    def setSampleRate(self, rate: int) -> None:
        self.rate, self.rate_set = rate, True

    def sampleRate(self) -> int:
        return self.rate

    def channelCount(self) -> int:
        return self.channels

    def sampleFormat(self):
        return self.sample


class _Device:
    def __init__(
        self, *, int16: bool = True, name: str = "Built-in Microphone"
    ) -> None:
        self.int16 = int16
        self.name = name
        self.asked: list = []

    def description(self) -> str:
        return self.name

    def isNull(self) -> bool:
        return False

    def preferredFormat(self) -> _Format:
        return _Format()

    def isFormatSupported(self, wanted: _Format) -> bool:
        self.asked.append((wanted.rate, wanted.channels, wanted.sample))
        return self.int16 or wanted.sample != _SampleFormat.Int16


class _Signal:
    def __init__(self) -> None:
        self.slots: list = []

    def connect(self, slot) -> None:
        self.slots.append(slot)

    def disconnect(self) -> None:
        self.slots = []

    def emit(self, *args) -> None:
        for slot in list(self.slots):
            slot(*args)


class _State(enum.Enum):
    ActiveState = 0
    StoppedState = 2


class _Error(enum.Enum):
    NoError = 0
    IOError = 2


class _Stream:
    def __init__(self) -> None:
        self.readyRead = _Signal()


class _Source:
    def __init__(self, device, wanted: _Format, _parent) -> None:
        self.device = device
        self.wanted = wanted
        self.stateChanged = _Signal()
        self.err = _Error.NoError
        self.stream = _Stream()

    def format(self) -> _Format:
        return self.wanted

    def setBufferSize(self, size: int) -> None:
        self.buffer_size = size

    def start(self) -> _Stream:
        self.buffer_at_start = getattr(self, "buffer_size", 0)
        return self.stream

    def error(self):
        return self.err

    def stop(self) -> None:
        self.stateChanged.emit(_State.StoppedState)

    def deleteLater(self) -> None:
        pass


@pytest.fixture
def qt(monkeypatch):
    device = _Device()
    usb = _Device(name="USB Microphone")
    sources: list[_Source] = []

    def source(*args):
        made = _Source(*args)
        sources.append(made)
        return made

    module = types.SimpleNamespace(
        QAudio=types.SimpleNamespace(State=_State, Error=_Error),
        QAudioFormat=_Format,
        QAudioSource=source,
        QMediaDevices=types.SimpleNamespace(
            defaultAudioInput=lambda: device, audioInputs=lambda: [device, usb]
        ),
    )
    monkeypatch.setitem(sys.modules, "PyQt6.QtMultimedia", module)
    monkeypatch.setattr(anki_compat, "main_window", lambda: None)
    return types.SimpleNamespace(device=device, usb=usb, sources=sources)


class TestWantedFormat:
    def test_the_devices_own_format_16_bit_when_supported(self):
        device = _Device()
        wanted = LiveMicInput.wanted_format(device, _Format)
        assert (wanted.rate, wanted.channels, wanted.sample) == (
            48000,
            2,
            _SampleFormat.Int16,
        )
        assert not wanted.rate_set  # never a forced 16 kHz

    def test_the_devices_own_format_as_is_without_16_bit(self):
        wanted = LiveMicInput.wanted_format(_Device(int16=False), _Format)
        assert (wanted.rate, wanted.sample) == (48000, _SampleFormat.Float)
        assert not wanted.rate_set


class TestStart:
    def test_it_opens_the_native_format(self, qt):
        pcm = LiveMicInput().start(lambda _chunk: None)
        assert pcm == PcmFormat(48000, 2, INT16)
        assert all(rate == 48000 for rate, _ch, _s in qt.device.asked)

    def test_a_float_device_streams_float(self, qt):
        qt.device.int16 = False
        assert LiveMicInput().start(lambda _chunk: None).encoding == FLOAT32

    def test_two_seconds_wait_while_the_main_thread_is_busy(self, qt):
        """Qt's own quarter of a second drops sound while a card is drawn (ADR-177)."""
        LiveMicInput().start(lambda _chunk: None)

        assert qt.sources[-1].buffer_at_start == 48000 * 2 * 2 * 2

    def test_a_stop_with_an_error_is_said(self, qt):
        stopped: list[str] = []
        LiveMicInput().start(lambda _chunk: None, stopped.append)
        source = qt.sources[-1]
        source.err = _Error.IOError

        source.stateChanged.emit(_State.StoppedState)

        assert stopped == ["IOError"]

    def test_a_stop_without_an_error_or_another_state_is_not(self, qt):
        stopped: list[str] = []
        LiveMicInput().start(lambda _chunk: None, stopped.append)
        source = qt.sources[-1]

        source.stateChanged.emit(_State.StoppedState)
        source.err = _Error.IOError
        source.stateChanged.emit(_State.ActiveState)

        assert stopped == []

    def test_its_own_stop_is_never_reported(self, qt):
        stopped: list[str] = []
        mic = LiveMicInput()
        mic.start(lambda _chunk: None, stopped.append)
        qt.sources[-1].err = _Error.IOError

        mic.stop()

        assert stopped == [] and not mic.active


class TestTheMicrophoneClosing:
    """``on_close``: told once an open stream is closed (a Bluetooth headset switches back)."""

    def test_closing_an_open_stream_is_said(self, qt):
        closed: list = []
        mic = LiveMicInput(on_close=lambda: closed.append(1))
        mic.start(lambda _chunk: None)

        mic.stop()

        assert closed == [1]

    def test_closing_with_nothing_open_says_nothing(self, qt):
        closed: list = []
        mic = LiveMicInput(on_close=lambda: closed.append(1))

        mic.stop()
        mic.start(lambda _chunk: None)  # a start closes nothing first: none was open

        assert closed == []


class TestAfterStop:
    def test_a_ready_read_queued_before_stop_never_touches_the_deleted_stream(self, qt):
        # Qt can deliver a readyRead already queued when stop() ran; reading the stream then
        # (deleted with its source) crashed Anki natively.
        chunks: list = []
        mic = LiveMicInput()
        mic.start(chunks.append)
        stream = qt.sources[-1].stream
        queued = list(stream.readyRead.slots)
        stream.readAll = lambda: (_ for _ in ()).throw(
            AssertionError("read after stop")
        )

        mic.stop()
        for slot in queued:
            slot()

        assert chunks == [] and stream.readyRead.slots == []


class TestTheChosenMicrophone:
    def test_the_system_default_unless_one_is_named(self, qt):
        LiveMicInput().start(lambda _chunk: None)

        assert qt.sources[-1].device is qt.device

    def test_a_named_microphone_is_opened(self, qt):
        LiveMicInput(device=lambda: "USB Microphone").start(lambda _chunk: None)

        assert qt.sources[-1].device is qt.usb

    def test_one_not_connected_is_the_system_default(self, qt):
        LiveMicInput(device=lambda: "Unplugged").start(lambda _chunk: None)

        assert qt.sources[-1].device is qt.device
