"""The Lookup dialog's Service port: moved at once, and a taken one said beside it.

The dialog is Qt and is not built: it is made with ``__new__`` and handed the two widgets the
port touches, so what it decides is what is tested.
"""

from __future__ import annotations

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.components import services  # noqa: E402
from omnia.gui.general.word_lookup.dialog import WordLookupSettingsDialog  # noqa: E402
from omnia.plugins.general.word_lookup.server import (  # noqa: E402
    PORT_CAPABILITY,
    PortControl,
)


class _Box:
    def __init__(self, value: int) -> None:
        self._value = value

    def value(self) -> int:
        return self._value


class _Note:
    def __init__(self) -> None:
        self.text, self.shown = "", False

    def setText(self, text: str) -> None:
        self.text = text

    def show(self) -> None:
        self.shown = True


def _dialog(port: int) -> WordLookupSettingsDialog:
    dialog = WordLookupSettingsDialog.__new__(WordLookupSettingsDialog)
    dialog._port = _Box(port)
    dialog._port_note = _Note()
    return dialog


def _publish(serving: bool, port: int, free: set[int]) -> list[int]:
    moves: list[int] = []

    def serve_on(target: int) -> bool:
        moves.append(target)
        return target in free

    services.provide(
        PORT_CAPABILITY, PortControl(lambda: port, lambda: serving, serve_on)
    )
    return moves


class TestTheServicePort:
    def test_an_unchanged_port_moves_nothing(self):
        moves = _publish(True, 8766, set())

        assert _dialog(8766)._move_port() is True and moves == []

    def test_a_free_port_is_moved_to_before_it_is_saved(self):
        moves = _publish(True, 8766, {9001})

        assert _dialog(9001)._move_port() is True and moves == [9001]

    def test_a_taken_port_is_said_and_keeps_the_dialog_open(self):
        _publish(True, 8766, set())
        dialog = _dialog(9002)

        assert dialog._move_port() is False
        assert dialog._port_note.shown
        assert "Port 9002 is in use" in dialog._port_note.text

    def test_without_the_service_the_port_is_saved_for_next_time(self):
        assert _dialog(9003)._move_port() is True
