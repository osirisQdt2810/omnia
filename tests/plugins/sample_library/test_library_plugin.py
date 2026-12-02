"""The plugin shell: registration, its default, and how the library is opened.

The library opens from its card in Omnia's settings (Configure) and nowhere else: enabling it
adds nothing to Anki's menus — the plugin is on by default precisely because it does nothing
on its own.
"""

from __future__ import annotations

import pytest

from omnia.core.registry import get_registered
from omnia.plugins.sample_library import SampleLibraryPlugin


@pytest.fixture()
def window(monkeypatch):
    import aqt
    from aqt.qt import FakeMainWindow

    window = FakeMainWindow()
    monkeypatch.setattr(aqt, "mw", window, raising=False)
    return window


class TestRegistration:
    def test_registered_under_its_config_namespace(self):
        assert get_registered()["sample_library"] is SampleLibraryPlugin

    def test_on_by_default_and_opened_through_its_own_dialog(self):
        plugin = SampleLibraryPlugin()

        assert plugin.enabled_by_default
        assert not plugin.always_on  # still a card the user can switch off
        # Configure opens the library dialog, which wins over the flat form; the only flat
        # key is the guide language, and the dialog's own EN / VI switch writes it.
        assert plugin.has_custom_config_dialog()
        assert [f.key for f in plugin.config_schema()] == ["guide_language"]


class TestNoMenuEntry:
    def test_enabling_and_disabling_touch_no_menu(self, window):
        from aqt.qt import QAction

        plugin = SampleLibraryPlugin()
        plugin.on_enable(object())

        assert window.findChildren(QAction) == []

        plugin.on_disable(object())

        assert window.findChildren(QAction) == []


class TestTheDialogModule:
    def test_imports_against_the_qt_stubs(self):
        # load the shared Qt stubs by path: "tests" is not a package and tests/gui is only on
        # sys.path when that folder happens to be collected first
        import importlib.util
        from pathlib import Path

        stubs = Path(__file__).resolve().parents[2] / "gui" / "aqt_stubs.py"
        spec = importlib.util.spec_from_file_location("aqt_stubs", stubs)
        aqt_stubs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(aqt_stubs)
        aqt_stubs.install_gui_stubs()
        from omnia.gui.sample_library import dialog

        assert dialog.SampleLibraryDialog.__name__ == "SampleLibraryDialog"
        assert set(dialog._BADGE_RGB) == set(dialog.SampleStatus)
