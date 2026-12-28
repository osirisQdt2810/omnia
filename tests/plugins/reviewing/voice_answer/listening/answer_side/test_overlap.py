"""The line that greys a setting which listens while something plays (``OverlapLine``, TODO 77): why the back
cannot listen over its audio on this computer now, from the microphone and the Bluetooth
headset choice the form shows."""

from __future__ import annotations

from typing import Optional

import pytest

from omnia.core.language.i18n import tr
from omnia.plugins.reviewing.voice_answer.listening.answer_side.overlap import (
    WAITS_FOR_OMNIA,
    OverlapLine,
    RoundOverlapLine,
)


class _Probe:
    def __init__(self, why: Optional[str]) -> None:
        self.why = why
        self.asked: list[tuple[str, bool]] = []

    def listen_over(self, microphone: str = "", kept_open: bool = False):
        self.asked.append((microphone, kept_open))
        return self.why


class TestTheLine:
    @pytest.mark.parametrize(
        ("why", "line"),
        [
            ("speakers", "Sound goes to speakers — it listens after the audio"),
            (
                "unknown",
                "Can't tell if sound goes to headphones — it listens after the audio",
            ),
        ],
    )
    def test_speakers_or_an_unknown_output_say_so(self, why, line):
        assert tr(OverlapLine(_Probe(why))({})) == line

    def test_one_bluetooth_headset_names_the_way_out(self):
        line = tr(OverlapLine(_Probe("switches"))({}))

        assert line.startswith("Your microphone is your Bluetooth headphones")
        assert "Keep the mic open" in line

    @pytest.mark.parametrize("why", ["speakers", "unknown", "switches"])
    def test_speaking_at_once_says_what_it_waits_for(self, why):
        line = tr(OverlapLine(_Probe(why), WAITS_FOR_OMNIA)({}))

        assert "it listens once Omnia has finished speaking" in line

    def test_headphones_say_nothing(self):
        assert OverlapLine(_Probe(""))({}) == ""

    def test_devices_that_cannot_be_read_say_nothing(self):
        assert OverlapLine(_Probe(None))({}) == ""

    def test_it_reads_the_microphone_and_the_headset_choice_on_screen(self):
        probe = _Probe("")

        OverlapLine(probe)({"microphone": "Desk Mic", "bluetooth_headset": "keep_open"})
        OverlapLine(probe)({"microphone": "", "bluetooth_headset": "wait"})

        assert probe.asked == [("Desk Mic", True), ("", False)]


class TestARound:
    def test_only_a_round_that_is_said_is_kept_waiting(self, monkeypatch):
        monkeypatch.setattr(OverlapLine, "__call__", lambda _self, _values: "speakers")
        line = RoundOverlapLine("done2_answer_by", "keyboard")

        assert line({"done2_answer_by": "keyboard"}) == ""
        assert line({"done2_answer_by": "voice", "done_answer_by": "keyboard"})
