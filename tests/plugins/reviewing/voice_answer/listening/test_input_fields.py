"""The line under the Bluetooth headset row (``HeadsetLine``): one headset or two devices, for
the microphone the form shows, read from this computer's devices (faked)."""

from __future__ import annotations

import sys
import types
from typing import Optional

import pytest

from omnia.core.intelligence.speech.audio.headset import HeadsetProbe
from omnia.core.language import i18n
from omnia.core.language.i18n import tr
from omnia.plugins.reviewing.voice_answer.listening.input_fields import HeadsetLine

_HEADSET = "AeroPhones X2"


class _Probe:
    def __init__(self, shared: Optional[str]) -> None:
        self.value = shared
        self.asked: list[str] = []

    def shared(self, microphone: str = "") -> Optional[str]:
        self.asked.append(microphone)
        return self.value


class TestTheLine:
    def test_one_headset_is_named(self):
        line = HeadsetLine(_Probe(_HEADSET))({"microphone": ""})

        assert tr(line) == (
            "Your microphone and speakers are the same Bluetooth headset: AeroPhones X2"
        )

    def test_two_devices_need_nothing(self):
        line = HeadsetLine(_Probe(""))({"microphone": "MacBook Air Microphone"})

        assert tr(line) == (
            "Your microphone and speakers are different devices — nothing to do"
        )

    def test_it_asks_about_the_microphone_the_form_shows(self):
        probe = _Probe("")

        HeadsetLine(probe)({"microphone": "USB Microphone"})
        HeadsetLine(probe)({})

        assert probe.asked == ["USB Microphone", ""]

    def test_devices_it_cannot_read_give_no_line(self):
        assert HeadsetLine(_Probe(None))({"microphone": ""}) == ""

    def test_it_reads_in_vietnamese_too(self):
        i18n.set_language("vi")

        line = HeadsetLine(_Probe(_HEADSET))({})

        assert (
            tr(line)
            == "Micro và loa của bạn là cùng một tai nghe Bluetooth: AeroPhones X2"
        )


class TestFedTheSystemsDeviceLists:
    """The line over a probe fed fake Qt device lists, as each system names a headset."""

    class _Device:
        def __init__(self, name: str, uid: str, default: bool = False) -> None:
            self._name, self._uid, self._default = name, uid, default

        def description(self) -> str:
            return self._name

        def id(self) -> bytes:
            return self._uid.encode()

        def isDefault(self) -> bool:
            return self._default

    @pytest.fixture
    def devices(self, monkeypatch):
        lists = types.SimpleNamespace(inputs=[], outputs=[])
        module = types.SimpleNamespace(
            QMediaDevices=types.SimpleNamespace(
                audioInputs=lambda: lists.inputs, audioOutputs=lambda: lists.outputs
            )
        )
        monkeypatch.setitem(sys.modules, "PyQt6.QtMultimedia", module)
        return lists

    def _line(self, transports: Optional[dict] = None, microphone: str = "") -> str:
        probe = HeadsetProbe(lambda: transports or {})
        return tr(HeadsetLine(probe)({"microphone": microphone}))

    def test_macos(self, devices):
        device = self._Device
        devices.inputs = [
            device(_HEADSET, "00-11-22-33-44-55:input", True),
            device("MacBook Air Microphone", "BuiltInMicrophoneDevice"),
        ]
        devices.outputs = [device(_HEADSET, "00-11-22-33-44-55:output", True)]
        transports = {
            "00-11-22-33-44-55:input": "blue",
            "00-11-22-33-44-55:output": "blue",
            "BuiltInMicrophoneDevice": "bltn",
        }

        assert self._line(transports).endswith(f"headset: {_HEADSET}")
        assert "different devices" in self._line(transports, "MacBook Air Microphone")

    def test_windows(self, devices):
        device = self._Device
        devices.inputs = [
            device(f"Headset ({_HEADSET} Hands-Free AG Audio)", "{0.0.1}.{a}", True),
            device("Microphone Array (Realtek(R) Audio)", "{0.0.1}.{b}"),
        ]
        devices.outputs = [
            device(f"Headphones ({_HEADSET} Stereo)", "{0.0.0}.{c}", True)
        ]

        assert self._line().endswith(f"headset: {_HEADSET}")
        assert "different devices" in self._line(
            microphone="Microphone Array (Realtek(R) Audio)"
        )

    def test_linux(self, devices):
        device = self._Device
        devices.inputs = [
            device(_HEADSET, "bluez_input.00_11_22_33_44_55.0", True),
            device("Built-in Audio Analog Stereo", "alsa_input.pci-0000_00_1f.3"),
        ]
        devices.outputs = [device(_HEADSET, "bluez_output.00_11_22_33_44_55.1", True)]

        assert self._line().endswith(f"headset: {_HEADSET}")
        assert "different devices" in self._line(
            microphone="Built-in Audio Analog Stereo"
        )
