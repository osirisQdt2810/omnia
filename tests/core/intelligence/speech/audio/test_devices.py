"""This computer's microphones by name; none headless, the system default when not found."""

from __future__ import annotations

import sys
import types

from omnia.core.intelligence.speech.audio.devices import Microphones


class _Device:
    def __init__(self, name: str) -> None:
        self.name = name

    def description(self) -> str:
        return self.name


def _qt(monkeypatch, *names: str) -> list[_Device]:
    devices = [_Device(name) for name in names]
    module = types.SimpleNamespace(
        QMediaDevices=types.SimpleNamespace(audioInputs=lambda: devices)
    )
    monkeypatch.setitem(sys.modules, "PyQt6.QtMultimedia", module)
    return devices


class TestMicrophones:
    def test_names_are_listed_once_each_in_the_systems_order(self, monkeypatch):
        _qt(monkeypatch, "Built-in", "USB", "Built-in", "")

        assert Microphones.names() == ("Built-in", "USB")

    def test_the_choices_start_with_the_system_default(self, monkeypatch):
        _qt(monkeypatch, "USB")

        assert Microphones.choices() == {"": "", "USB": "USB"}

    def test_none_without_qt(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "PyQt6.QtMultimedia", None)

        assert Microphones.names() == ()

    def test_find_by_name_else_none(self, monkeypatch):
        _built_in, usb = _qt(monkeypatch, "Built-in", "USB")

        assert Microphones.find("USB") is usb
        assert Microphones.find("Unplugged") is None
        assert Microphones.find("") is None


class TestAnotherMicrophone:
    """ADR-117: the one offered when the chosen microphone sends no sound."""

    def test_the_computers_own_microphone_first(self):
        names = ("BT Headset", "USB Mic", "MacBook Air Microphone")

        assert Microphones.pick_other(names, "BT Headset") == "MacBook Air Microphone"

    def test_windows_names_its_built_in_one_an_array(self):
        names = ("Headset (BT Headset)", "Microphone Array (Realtek(R) Audio)")

        assert Microphones.pick_other(names, "Headset (BT Headset)") == names[1]

    def test_else_the_first_other_one(self):
        assert Microphones.pick_other(("A", "B"), "A") == "B"

    def test_none_when_it_is_the_only_one(self):
        assert Microphones.pick_other(("A",), "A") == ""

    def test_never_the_silent_one_itself(self):
        names = ("MacBook Pro Microphone", "USB")

        assert Microphones.pick_other(names, "MacBook Pro Microphone") == "USB"

    def test_listed_from_qt(self, monkeypatch):
        _qt(monkeypatch, "BT Headset", "MacBook Air Microphone")

        assert Microphones.instead_of("BT Headset") == "MacBook Air Microphone"
