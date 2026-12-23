"""``CoreAudio``: how each device is connected, read from macOS's frameworks with ``ctypes``."""

from __future__ import annotations

import sys

import pytest

from omnia.core.intelligence.speech.audio.headset import CoreAudio
from omnia.core.intelligence.speech.audio.headset import coreaudio as module


class TestTheTransports:
    def test_off_macos_it_knows_nothing(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "win32")

        assert CoreAudio.transports() == {}

    def test_a_framework_that_cannot_be_loaded_costs_only_the_transports(
        self, monkeypatch
    ):
        monkeypatch.setattr(sys, "platform", "darwin")
        monkeypatch.setattr(module.ctypes.util, "find_library", lambda _name: None)
        CoreAudio._frameworks.cache_clear()

        assert CoreAudio.transports() == {}

    @pytest.mark.skipif(sys.platform != "darwin", reason="CoreAudio is macOS's")
    def test_on_macos_each_device_has_its_four_characters(self):
        found = CoreAudio.transports()

        # A runner may have no audio device at all; each one it has reads as four characters.
        assert all(isinstance(uid, str) and uid for uid in found)
        assert all(len(transport) == 4 for transport in found.values())


class TestTheDefaultOutput:
    def test_off_macos_it_knows_nothing(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "linux")

        assert CoreAudio.default_output() is None

    def test_a_framework_that_cannot_be_loaded_tells_nothing(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "darwin")
        monkeypatch.setattr(module.ctypes.util, "find_library", lambda _name: None)
        CoreAudio._frameworks.cache_clear()

        assert CoreAudio.default_output() is None

    @pytest.mark.skipif(sys.platform != "darwin", reason="CoreAudio is macOS's")
    def test_on_macos_it_is_a_uid_and_a_rate(self):
        CoreAudio._frameworks.cache_clear()
        read = CoreAudio.default_output()

        # A runner may have no output at all; one it has reads as a UID and a rate in Hz.
        assert read is None or (read[0] and read[1] > 0)


class TestTheOutputsDataSource:
    def test_off_macos_it_knows_nothing(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "win32")

        assert CoreAudio.output_source() == ""

    def test_a_framework_that_cannot_be_loaded_tells_nothing(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "darwin")
        monkeypatch.setattr(module.ctypes.util, "find_library", lambda _name: None)
        CoreAudio._frameworks.cache_clear()

        assert CoreAudio.output_source() == ""

    @pytest.mark.skipif(sys.platform != "darwin", reason="CoreAudio is macOS's")
    def test_on_macos_it_is_four_characters_or_none(self):
        CoreAudio._frameworks.cache_clear()

        # A runner may have no output, or one without a data source (a USB or Bluetooth one).
        assert len(CoreAudio.output_source()) in (0, 4)


class TestFourCharacterCodes:
    @pytest.mark.parametrize(
        ("code", "chars"),
        [(0x626C7565, "blue"), (0x626C6561, "blea"), (0x626C746E, "bltn")],
    )
    def test_a_code_reads_as_its_characters(self, code, chars):
        assert CoreAudio.four_chars(code) == chars
