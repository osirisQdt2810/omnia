"""Recording a shortcut: the capture dialog's rules, and the settings dialog's round trip.

There is no Qt here to build the dialog with, so its decisions are checked where they are pure
(``recorded_value``, ``CapturedShortcut``), and the settings dialog's ``capture-shortcut`` op
with a stand-in recorder. The real ``QKeySequenceEdit`` is driven by the smoke harness
(``tests/smoke/run_smoke.py``), under Anki's own Qt.
"""

from __future__ import annotations

import json

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.settings import dialog as dialog_module  # noqa: E402
from omnia.gui.settings.controls.shortcut_capture import (  # noqa: E402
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
    monkeypatch.setattr(dialog_module, "ShortcutCaptureDialog", _Recorder)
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
