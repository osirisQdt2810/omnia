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
