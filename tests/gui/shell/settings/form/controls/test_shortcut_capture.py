"""Recording a shortcut: the capture dialog's rules, and the settings dialog's round trip.

There is no Qt here to build the dialog with, so its decisions are checked where they are pure
(``recorded_value``, ``CapturedShortcut``), on a dialog made without its constructor with a
stand-in key sequence (what a recording means and when a clash is named), and the settings
dialog's ``capture-shortcut`` op with a stand-in recorder. The real ``QKeySequenceEdit`` is
driven by the smoke harness (``tests/smoke/run_smoke.py``), under Anki's own Qt.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.shell.settings import dialog as dialog_module  # noqa: E402
from omnia.gui.shell.settings.form.controls import shortcut_capture  # noqa: E402
from omnia.gui.shell.settings.form.controls.shortcut_capture import (  # noqa: E402
    CapturedShortcut,
    recorded_value,
)


class TestWhatAPressMeans:
    def test_a_combination_is_the_shortcut(self):
        assert recorded_value("Ctrl+Shift+R") == "Ctrl+Shift+R"

    def test_escape_alone_cancels(self):
        assert recorded_value("Esc") is None

    @pytest.mark.parametrize("key", ["Backspace", "Del"])
    def test_backspace_or_delete_alone_clears(self, key):
        assert recorded_value(key) == ""

    def test_a_modified_escape_is_a_shortcut_like_any_other(self):
        assert recorded_value("Shift+Esc") == "Shift+Esc"


class TestWhatThePageIsSent:
    def test_the_payload_names_its_parts_as_the_page_reads_them(self):
        captured = CapturedShortcut("Ctrl+Shift+R", "⇧⌘R", ("Speed up audio",))

        assert captured.payload() == {
            "value": "Ctrl+Shift+R",
            "display": "⇧⌘R",
            "takenBy": ["Speed up audio"],
        }


class _Sequence:
    """A key sequence of chords, read back as Qt's portable text joins them."""

    def __init__(self, *chords: str) -> None:
        self._chords = chords

    def count(self) -> int:
        return len(self._chords)

    def __getitem__(self, index: int) -> str:
        return self._chords[index]

    def isEmpty(self) -> bool:
        return not self._chords

    def toString(self, _format: object = None) -> str:
        return ", ".join(self._chords)


class _KeySequence(_Sequence):
    """``QKeySequence(chord)`` and its format names, for ``_recorded``."""

    SequenceFormat = type("SequenceFormat", (), {"PortableText": 0, "NativeText": 1})

    def __init__(self, chord: str = "") -> None:
        super().__init__(*([chord] if chord else []))


class _Line:
    def __init__(self) -> None:
        self.text, self.visible, self.cleared = "", False, 0

    def setText(self, text: str) -> None:
        self.text = text

    def setVisible(self, on: bool) -> None:
        self.visible = on

    def clear(self) -> None:
        self.cleared += 1


@pytest.fixture
def recorder_dialog(monkeypatch):
    """A ShortcutCaptureDialog made without its constructor, on stand-in widgets."""
    monkeypatch.setattr(shortcut_capture, "QKeySequence", _KeySequence)

    def make(current: str, holders: dict[str, list[str]]):
        dialog = shortcut_capture.ShortcutCaptureDialog.__new__(
            shortcut_capture.ShortcutCaptureDialog
        )
        dialog._current = current
        dialog._value = current
        dialog._taken = lambda value: holders.get(value, [])
        dialog._holders = ()
        dialog._warning = _Line()
        dialog._edit = _Line()
        dialog.rejected_ = False
        dialog.reject = lambda: setattr(dialog, "rejected_", True)
        return dialog

    return make


class TestTheRecorder:
    def test_a_recorded_chord_is_held(self, recorder_dialog):
        dialog = recorder_dialog("F9", {})

        dialog._recorded(_Sequence("Ctrl+Shift+R"))

        assert dialog._value == "Ctrl+Shift+R"

    def test_only_the_first_chord_of_a_sequence_is_kept(self, recorder_dialog):
        # Qt before 6.5 has no single-chord limit.
        dialog = recorder_dialog("", {})

        dialog._recorded(_Sequence("Ctrl+K", "X"))

        assert dialog._value == "Ctrl+K"

    def test_escape_cancels_and_keeps_what_was_there(self, recorder_dialog):
        dialog = recorder_dialog("F9", {})

        dialog._recorded(_Sequence("Esc"))

        assert dialog.rejected_ and dialog._value == "F9"

    def test_backspace_empties_the_editor(self, recorder_dialog):
        dialog = recorder_dialog("F9", {})

        dialog._recorded(_Sequence("Backspace"))
        dialog._recorded(_Sequence())  # what clearing the editor emits

        assert dialog._edit.cleared == 1 and dialog._value == ""

    def test_keys_a_menu_action_holds_are_named(self, recorder_dialog):
        dialog = recorder_dialog("F9", {"]": ["Speed up"]})

        dialog._recorded(_Sequence("]"))

        assert dialog._holders == ("Speed up",)
        assert dialog._warning.visible and "Speed up" in dialog._warning.text

    def test_the_fields_own_keys_are_no_clash(self, recorder_dialog):
        # Its own action holds them; naming it would warn about the field itself.
        dialog = recorder_dialog("]", {"]": ["Speed up"]})

        dialog._recorded(_Sequence("]"))

        assert dialog._holders == () and not dialog._warning.visible


class _Recorder:
    """Stands in for ShortcutCaptureDialog: answers as a learner who pressed ``keys``."""

    opened: list[tuple[str, str]] = []

    def __init__(self, current: str, label: str = "", parent: object = None) -> None:
        _Recorder.opened.append((current, label))
        self._keys = _Recorder.keys

    def exec(self) -> bool:
        return self._keys is not None

    def captured(self) -> CapturedShortcut:
        return CapturedShortcut(self._keys or "", f"<{self._keys}>", ())


class _Dialog(dialog_module.SettingsDialog):
    def __init__(self) -> None:  # deliberately NOT SettingsDialog's: no Qt here
        self.evaluated: list[str] = []

    def eval_js(self, js: str) -> None:
        self.evaluated.append(js)


@pytest.fixture
def recorder(monkeypatch):
    _Recorder.opened = []
    from omnia.gui.shell.settings.ops import config as config_ops

    monkeypatch.setattr(config_ops, "ShortcutCaptureDialog", _Recorder)
    return _Recorder


class TestTheCaptureOp:
    def test_the_page_can_ask_for_it(self):
        assert dialog_module.HANDLERS["capture-shortcut"] == "_on_capture_shortcut"

    def test_the_recorder_opens_on_the_current_keys_and_answers_the_page(
        self, recorder
    ):
        recorder.keys = "F9"
        dialog = _Dialog()

        dialog._on_capture_shortcut(
            {"key": "shortcut", "value": "Ctrl+Shift+R", "label": "Record shortcut"}
        )

        assert recorder.opened == [("Ctrl+Shift+R", "Record shortcut")]
        (js,) = dialog.evaluated
        assert js.startswith('window.omniaSettings.setShortcut("shortcut", ')
        sent = json.loads(js[len('window.omniaSettings.setShortcut("shortcut", ') : -2])
        assert sent == {"value": "F9", "display": "<F9>", "takenBy": []}

    def test_a_cancelled_recording_changes_nothing_on_the_page(self, recorder):
        recorder.keys = None
        dialog = _Dialog()

        dialog._on_capture_shortcut({"key": "shortcut", "value": "F9"})

        assert dialog.evaluated == []

    def test_a_request_without_a_field_opens_nothing(self, recorder):
        recorder.keys = "F9"

        _Dialog()._on_capture_shortcut({"value": "F9"})

        assert recorder.opened == []


class _Acting:
    """A feature with a button under one of its fields."""

    def __init__(self) -> None:
        self.acted: list = []

    def field_action(self, key, value, parent=None, repo=None) -> None:
        self.acted.append((key, value, parent, repo))


class TestTheFieldActionOp:
    """ADR-117: the button under a field asks the open pane's feature to act."""

    def test_the_page_can_ask_for_it(self):
        assert dialog_module.HANDLERS["field-action"] == "_on_field_action"

    def test_the_open_panes_feature_acts_on_the_value_on_screen(self):
        feature = _Acting()
        dialog = _Dialog()
        dialog._pane = "voice_answer"
        dialog._manager = SimpleNamespace(config="repo")
        dialog._plugin = lambda plugin_id: (
            feature if plugin_id == "voice_answer" else None
        )
        dialog._config_ops = __import__(
            "omnia.gui.shell.settings.ops.config", fromlist=["ConfigOps"]
        ).ConfigOps(dialog)

        dialog._on_field_action({"key": "microphone", "value": "USB Mic"})

        assert feature.acted == [("microphone", "USB Mic", dialog, "repo")]

    def test_nothing_without_a_key_or_a_feature(self):
        feature = _Acting()
        dialog = _Dialog()
        dialog._pane = ""
        dialog._plugin = lambda _plugin_id: None
        dialog._config_ops = __import__(
            "omnia.gui.shell.settings.ops.config", fromlist=["ConfigOps"]
        ).ConfigOps(dialog)

        dialog._on_field_action({"key": "microphone"})
        dialog._plugin = lambda _plugin_id: feature
        dialog._on_field_action({"value": "x"})

        assert feature.acted == []
