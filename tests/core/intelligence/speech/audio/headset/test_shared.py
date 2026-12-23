"""``SharedHeadset``: one Bluetooth headset that is both the microphone and the speakers, told
from the device lists each system gives (fake ones, named and identified as each system does).
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.audio.headset import AudioEndpoint, SharedHeadset

#: A made-up headset and address (no real device's).
_HEADSET = "AeroPhones X2"
_ADDRESS = "00-11-22-33-44-55"


def _mac() -> tuple[list[AudioEndpoint], list[AudioEndpoint]]:
    """A Mac with the headset connected: CoreAudio's UIDs and transports, as Qt and ctypes
    read them."""
    inputs = [
        AudioEndpoint(_HEADSET, f"{_ADDRESS}:input", "blue", default=True),
        AudioEndpoint("MacBook Air Microphone", "BuiltInMicrophoneDevice", "bltn"),
    ]
    outputs = [
        AudioEndpoint(_HEADSET, f"{_ADDRESS}:output", "blue", default=True),
        AudioEndpoint("MacBook Air Speakers", "BuiltInSpeakerDevice", "bltn"),
    ]
    return inputs, outputs


def _windows() -> tuple[list[AudioEndpoint], list[AudioEndpoint]]:
    """A Windows PC: the headset's two endpoints named for role and profile."""
    inputs = [
        AudioEndpoint(
            f"Headset ({_HEADSET} Hands-Free AG Audio)",
            "{0.0.1.00000000}.{a}",
            "",
            True,
        ),
        AudioEndpoint("Microphone Array (Realtek(R) Audio)", "{0.0.1.00000000}.{b}"),
    ]
    outputs = [
        AudioEndpoint(
            f"Headphones ({_HEADSET} Stereo)", "{0.0.0.00000000}.{c}", "", True
        ),
        AudioEndpoint("Speakers (Realtek(R) Audio)", "{0.0.0.00000000}.{d}"),
    ]
    return inputs, outputs


def _linux() -> tuple[list[AudioEndpoint], list[AudioEndpoint]]:
    """A Linux desktop on PipeWire: a source and a sink carrying ``bluez`` and the address."""
    address = _ADDRESS.replace("-", "_")
    inputs = [
        AudioEndpoint(_HEADSET, f"bluez_input.{address}.0", default=True),
        AudioEndpoint("Built-in Audio Analog Stereo", "alsa_input.pci-0000_00_1f.3"),
    ]
    outputs = [
        AudioEndpoint(_HEADSET, f"bluez_output.{address}.1", default=True),
        AudioEndpoint("Built-in Audio Analog Stereo", "alsa_output.pci-0000_00_1f.3"),
    ]
    return inputs, outputs


class TestOneHeadset:
    @pytest.mark.parametrize("devices", [_mac, _windows, _linux])
    def test_the_defaults_are_the_headset_on_every_system(self, devices):
        inputs, outputs = devices()

        assert SharedHeadset.among(inputs, outputs) == _HEADSET

    @pytest.mark.parametrize("devices", [_mac, _windows, _linux])
    def test_the_headset_chosen_by_name_while_the_speakers_are_it(self, devices):
        inputs, outputs = devices()
        inputs = [AudioEndpoint(e.name, e.uid, e.transport) for e in inputs]
        inputs[1] = AudioEndpoint(
            inputs[1].name, inputs[1].uid, inputs[1].transport, True
        )

        assert SharedHeadset.among(inputs, outputs, inputs[0].name) == _HEADSET

    def test_pulseaudios_older_names_count_too(self):
        address = _ADDRESS.replace("-", "_")
        mic = AudioEndpoint(_HEADSET, f"bluez_source.{address}.headset_head_unit")
        speakers = AudioEndpoint(_HEADSET, f"bluez_sink.{address}.a2dp_sink")

        assert SharedHeadset.name_of(mic, speakers) == _HEADSET

    def test_a_second_device_of_a_name_on_windows_is_still_it(self):
        mic = AudioEndpoint(f"Headset (2- {_HEADSET} Hands-Free)")
        speakers = AudioEndpoint(f"Headphones (2- {_HEADSET})")

        assert SharedHeadset.name_of(mic, speakers) == _HEADSET


class TestTwoDevices:
    @pytest.mark.parametrize("devices", [_mac, _windows, _linux])
    def test_the_computers_own_microphone_with_the_headset_playing(self, devices):
        inputs, outputs = devices()

        assert SharedHeadset.among(inputs, outputs, inputs[1].name) == ""

    @pytest.mark.parametrize("devices", [_mac, _windows, _linux])
    def test_the_headset_microphone_with_the_computers_speakers(self, devices):
        inputs, outputs = devices()
        outputs = [
            AudioEndpoint(e.name, e.uid, e.transport, default=not e.default)
            for e in outputs
        ]

        assert SharedHeadset.among(inputs, outputs) == ""

    def test_two_headsets_on_a_mac_are_two(self):
        mic = AudioEndpoint(_HEADSET, f"{_ADDRESS}:input", "blue")
        speakers = AudioEndpoint("Other Buds", "66-77-88-99-AA-BB:output", "blue")

        assert SharedHeadset.name_of(mic, speakers) == ""

    def test_a_windows_laptops_own_microphone_and_speakers_are_no_headset(self):
        # One name ("Realtek(R) Audio") but no Bluetooth profile: never switches.
        inputs, outputs = _windows()

        assert SharedHeadset.name_of(inputs[1], outputs[1]) == ""

    def test_a_wired_usb_headset_is_no_bluetooth_headset(self):
        mic = AudioEndpoint("Headset Microphone (USB Headset H1)")
        speakers = AudioEndpoint("Headset Earphone (USB Headset H1)")

        assert SharedHeadset.name_of(mic, speakers) == ""

    def test_a_mac_device_of_another_transport_is_no_headset(self):
        mic = AudioEndpoint(_HEADSET, "usb-mic", "usb ")
        speakers = AudioEndpoint(_HEADSET, "usb-out", "usb ")

        assert SharedHeadset.name_of(mic, speakers) == ""


class TestNothingToTell:
    def test_no_default_output(self):
        inputs, outputs = _mac()

        assert SharedHeadset.among(inputs, [outputs[1]]) is None

    def test_no_microphone(self):
        _inputs, outputs = _mac()

        assert SharedHeadset.among([], outputs) is None


class TestTheCoreOfAName:
    @pytest.mark.parametrize(
        ("name", "core"),
        [
            (f"Headset ({_HEADSET} Hands-Free AG Audio)", _HEADSET),
            (f"Headphones ({_HEADSET} Stereo)", _HEADSET),
            (f"Headphones (2- {_HEADSET})", _HEADSET),
            ("Microphone Array (Realtek(R) Audio)", "Realtek(R) Audio"),
            (_HEADSET, _HEADSET),
        ],
    )
    def test_role_and_profile_words_go(self, name, core):
        assert SharedHeadset.core(name) == core

    def test_an_address_is_read_from_a_mac_or_linux_id_only(self):
        assert AudioEndpoint("x", f"{_ADDRESS}:input").address == "001122334455"
        assert AudioEndpoint("x", "bluez_output.00_11_22_33_44_55.1").address == (
            "001122334455"
        )
        assert AudioEndpoint("x", "{0.0.1.00000000}.{a1b2}").address == ""
        assert AudioEndpoint("x", "BuiltInMicrophoneDevice").address == ""
