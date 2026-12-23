"""``Headphones``: whether the sound goes to headphones, and whether a microphone may listen while
it plays (TODO 77)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.audio.headset import (
    HEADPHONES,
    SPEAKERS,
    SWITCHES,
    UNKNOWN,
    AudioEndpoint,
    Headphones,
)


class TestWhereTheSoundGoes:
    @pytest.mark.parametrize(
        ("output", "source", "kind"),
        [
            # The Mac's own output: its data source says the jack or its speakers.
            (AudioEndpoint("MacBook Air Speakers", transport="bltn"), "ispk", SPEAKERS),
            (
                AudioEndpoint("MacBook Air Speakers", transport="bltn"),
                "hdpn",
                HEADPHONES,
            ),
            (AudioEndpoint("External Headphones", transport="bltn"), "", HEADPHONES),
            # Bluetooth: worn, unless its name says it is a speaker.
            (AudioEndpoint("AeroPhones X2", transport="blue"), "", HEADPHONES),
            (AudioEndpoint("AeroPhones X2", transport="blea"), "", HEADPHONES),
            (AudioEndpoint("Party Speaker", transport="blue"), "", SPEAKERS),
            (
                AudioEndpoint(
                    "AeroPhones X2", uid="bluez_sink.00_11_22_33_44_55.a2dp_sink"
                ),
                "",
                HEADPHONES,
            ),
            # Windows names its endpoints for their role.
            (AudioEndpoint("Headphones (AeroPhones X2 Stereo)"), "", HEADPHONES),
            (
                AudioEndpoint("Headset (AeroPhones X2 Hands-Free AG Audio)"),
                "",
                HEADPHONES,
            ),
            (AudioEndpoint("Speakers (Realtek(R) Audio)"), "", SPEAKERS),
            (AudioEndpoint("Studio Display", transport="dprt"), "", SPEAKERS),
            # Nothing says: unknown.
            (AudioEndpoint("USB Audio Device", transport="usb "), "", UNKNOWN),
            (AudioEndpoint("Line Out"), "", UNKNOWN),
        ],
    )
    def test_each_output(self, output, source, kind):
        assert Headphones.kind(output, source) == kind


class TestWhetherItMayListenOver:
    def test_headphones_with_a_separate_microphone_may(self):
        assert Headphones.blocker(HEADPHONES, "", kept_open=False) == ""

    def test_one_headset_kept_open_may(self):
        assert Headphones.blocker(HEADPHONES, "AeroPhones X2", kept_open=True) == ""

    def test_one_headset_opened_per_take_would_switch(self):
        assert (
            Headphones.blocker(HEADPHONES, "AeroPhones X2", kept_open=False) == SWITCHES
        )

    def test_speakers_never(self):
        assert Headphones.blocker(SPEAKERS, "", kept_open=True) == SPEAKERS

    def test_an_unknown_output_never(self):
        assert Headphones.blocker(UNKNOWN, "", kept_open=True) == UNKNOWN

    def test_a_microphone_that_cannot_be_told_never_unless_kept_open(self):
        assert Headphones.blocker(HEADPHONES, None, kept_open=False) == UNKNOWN
        assert Headphones.blocker(HEADPHONES, None, kept_open=True) == ""
