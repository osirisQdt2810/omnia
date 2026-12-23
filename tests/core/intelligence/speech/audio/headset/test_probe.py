"""``HeadsetProbe``: this computer's devices read through Qt (faked here), with macOS's
transports, and the headset they share."""

from __future__ import annotations

import sys
import types

import pytest

from omnia.core.intelligence.speech.audio.headset import (
    SPEAKERS,
    SWITCHES,
    HeadsetProbe,
)

_HEADSET = "AeroPhones X2"


class _Device:
    """A ``QAudioDevice``: its name, its id (a ``QByteArray``, read as bytes) and default."""

    def __init__(self, name: str, uid: str, default: bool = False) -> None:
        self._name, self._uid, self._default = name, uid, default

    def description(self) -> str:
        return self._name

    def id(self) -> bytes:
        return self._uid.encode()

    def isDefault(self) -> bool:
        return self._default


@pytest.fixture
def qt(monkeypatch):
    devices = types.SimpleNamespace(
        inputs=[
            _Device(_HEADSET, "00-11-22-33-44-55:input", default=True),
            _Device("MacBook Air Microphone", "BuiltInMicrophoneDevice"),
        ],
        outputs=[
            _Device(_HEADSET, "00-11-22-33-44-55:output", default=True),
            _Device("MacBook Air Speakers", "BuiltInSpeakerDevice"),
        ],
    )
    module = types.SimpleNamespace(
        QMediaDevices=types.SimpleNamespace(
            audioInputs=lambda: devices.inputs, audioOutputs=lambda: devices.outputs
        )
    )
    monkeypatch.setitem(sys.modules, "PyQt6.QtMultimedia", module)
    return devices


def _transports() -> dict[str, str]:
    return {
        "00-11-22-33-44-55:input": "blue",
        "00-11-22-33-44-55:output": "blue",
        "BuiltInMicrophoneDevice": "bltn",
        "BuiltInSpeakerDevice": "bltn",
    }


class TestTheSharedHeadset:
    def test_the_default_microphone_and_speakers_are_the_headset(self, qt):
        assert HeadsetProbe(_transports).shared() == _HEADSET

    def test_the_built_in_microphone_chosen_is_another_device(self, qt):
        assert HeadsetProbe(_transports).shared("MacBook Air Microphone") == ""

    def test_the_transports_are_read_with_each_device(self, qt):
        inputs, outputs = HeadsetProbe(_transports).devices()

        assert [(e.name, e.transport, e.default) for e in inputs] == [
            (_HEADSET, "blue", True),
            ("MacBook Air Microphone", "bltn", False),
        ]
        assert outputs[0].uid == "00-11-22-33-44-55:output"

    def test_without_transports_the_ids_still_tell(self, qt):
        assert HeadsetProbe(dict).shared() == _HEADSET


class TestNothingToTell:
    def test_headless_it_cannot_tell(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "PyQt6.QtMultimedia", None)

        assert HeadsetProbe(_transports).shared() is None

    def test_a_backend_that_cannot_list_its_devices_cannot_tell(self, qt, monkeypatch):
        def broken():
            raise RuntimeError("no audio backend")

        qt_module = sys.modules["PyQt6.QtMultimedia"]
        monkeypatch.setattr(qt_module.QMediaDevices, "audioOutputs", broken)

        assert HeadsetProbe(_transports).shared() is None

    def test_nothing_connected_cannot_tell(self, qt):
        qt.inputs, qt.outputs = [], []

        assert HeadsetProbe(_transports).shared() is None


class TestWhatTheSpeakersAreDoing:
    def test_on_macos_it_is_their_sample_rate(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "darwin")
        probe = HeadsetProbe(
            _transports, lambda: ("00-11-22-33-44-55:output", 16_000.0)
        )

        state = probe.output()

        assert (state.endpoint.uid, state.rate) == (
            "00-11-22-33-44-55:output",
            16_000.0,
        )

    def test_on_macos_a_rate_that_cannot_be_read_tells_nothing(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "darwin")

        assert HeadsetProbe(_transports, lambda: None).output() is None

    def test_elsewhere_it_is_the_default_output_and_every_one_listed(
        self, qt, monkeypatch
    ):
        monkeypatch.setattr(sys, "platform", "win32")

        state = HeadsetProbe(dict, lambda: None).output()

        assert state.endpoint.name == _HEADSET
        assert state.listed == {"00-11-22-33-44-55:output", "BuiltInSpeakerDevice"}
        assert state.rate == 0.0

    def test_elsewhere_with_no_default_output_it_tells_nothing(self, qt, monkeypatch):
        monkeypatch.setattr(sys, "platform", "linux")
        qt.outputs = [_Device("Speakers", "alsa_output.pci")]

        assert HeadsetProbe(dict, lambda: None).output() is None


class TestListeningOverTheSpeakers:
    def test_one_headset_opened_per_take_would_switch(self, qt):
        assert HeadsetProbe(_transports, source=str).listen_over() == SWITCHES

    def test_one_headset_kept_open_may(self, qt):
        assert HeadsetProbe(_transports, source=str).listen_over(kept_open=True) == ""

    def test_the_built_in_microphone_beside_the_headset_may(self, qt):
        probe = HeadsetProbe(_transports, source=str)

        assert probe.listen_over("MacBook Air Microphone") == ""

    def test_the_macs_own_speakers_never(self, qt):
        qt.outputs = [_Device("MacBook Air Speakers", "BuiltInSpeakerDevice", True)]

        probe = HeadsetProbe(_transports, source=lambda: "ispk")

        assert probe.listen_over("MacBook Air Microphone", kept_open=True) == SPEAKERS

    def test_headless_it_cannot_tell(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "PyQt6.QtMultimedia", None)

        assert HeadsetProbe(_transports, source=str).listen_over() is None

    def test_no_default_output_cannot_tell(self, qt):
        qt.outputs = [_Device("Speakers", "alsa_output.pci")]

        assert HeadsetProbe(_transports, source=str).listen_over() is None
