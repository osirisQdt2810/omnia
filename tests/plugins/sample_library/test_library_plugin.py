"""The plugin shell: always there, never a card, and the host of the sample features.

The Sample Library is not a feature one switches on (ADR-040): it has its own button in Omnia's
settings, adds nothing to Anki's menus, and hosts the sample features, which start with it on
the note types they are on for.
"""

from __future__ import annotations

import types

import pytest

from omnia.core import anki_compat
from omnia.core.registry import get_registered
from omnia.core.reviewer.web_injector import WebInjector
from omnia.plugins.sample_library import SampleLibraryPlugin
from tests.plugins.sample_library.library_fakes import FakeRepo


@pytest.fixture()
def window(monkeypatch):
    import aqt
    from aqt.qt import FakeMainWindow

    window = FakeMainWindow()
    monkeypatch.setattr(aqt, "mw", window, raising=False)
    return window


def _ctx(repo: FakeRepo, web: WebInjector, reloads: list[str] | None = None):
    return types.SimpleNamespace(
        plugin_id="sample_library",
        config=repo,
        web=web,
        reload_self=lambda: (reloads if reloads is not None else []).append("reload"),
    )


@pytest.fixture
def interview_installed(monkeypatch):
    """The collection holds the Interview Speaking note type (name match, no record)."""
    monkeypatch.setattr(
        anki_compat, "note_type_names", lambda: ["Interview Speaking", "Basic"]
    )
    monkeypatch.setattr(anki_compat, "reviewer_eval", lambda _js: None)


class TestRegistration:
    def test_registered_under_its_config_namespace(self):
        assert get_registered()["sample_library"] is SampleLibraryPlugin

    def test_always_on_and_opened_through_its_own_dialog(self):
        plugin = SampleLibraryPlugin()

        # No card and no switch: a stored [plugins.sample_library] enabled is read by nothing.
        assert plugin.always_on
        assert not plugin.settings_section
        assert plugin.has_custom_config_dialog()
        assert [f.key for f in plugin.config_schema()] == ["guide_language"]

    def test_owns_the_sections_of_the_features_it_hosts(self):
        # So Sync offers [thread_view] with the library's settings.
        assert SampleLibraryPlugin.config_sections() == (
            "sample_library",
            "thread_view",
        )


class TestHostingTheSampleFeatures:
    def test_enabling_starts_conversation_view_on_the_samples_note_type(
        self, window, interview_installed
    ):
        web = WebInjector()
        SampleLibraryPlugin().on_enable(_ctx(FakeRepo(), web))

        assert "omnia-style-thread_view" in web.collect_js("question")

    def test_its_old_switch_stored_off_keeps_it_off_there(
        self, window, interview_installed
    ):
        web = WebInjector()
        repo = FakeRepo(enabled={"thread_view": False})
        SampleLibraryPlugin().on_enable(_ctx(repo, web))

        assert web.collect_js("question") == ""

    def test_disabling_stops_every_feature(self, window, interview_installed):
        web = WebInjector()
        plugin = SampleLibraryPlugin()
        plugin.on_enable(_ctx(FakeRepo(), web))

        plugin.on_disable(_ctx(FakeRepo(), web))

        assert web.collect_js("question") == ""
        assert web._router.dispatch("omnia:thread_view:load:1", None) == (False, None)

    def test_the_dialog_restarts_the_features_through_the_reload(
        self, window, interview_installed, monkeypatch
    ):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.sample_library import dialog

        opened = {}
        monkeypatch.setattr(
            dialog,
            "SampleLibraryDialog",
            lambda repo, parent, **kw: opened.update(kw) or "dialog",
        )
        reloads: list[str] = []
        plugin = SampleLibraryPlugin()
        plugin.on_enable(_ctx(FakeRepo(), WebInjector(), reloads))

        assert plugin.custom_config_dialog(FakeRepo(), None) == "dialog"
        opened["on_features_changed"]()

        assert reloads == ["reload"]


class TestNoMenuEntry:
    def test_enabling_and_disabling_touch_no_menu(self, window, interview_installed):
        from aqt.qt import QAction

        plugin = SampleLibraryPlugin()
        plugin.on_enable(_ctx(FakeRepo(), WebInjector()))

        assert window.findChildren(QAction) == []

        plugin.on_disable(_ctx(FakeRepo(), WebInjector()))

        assert window.findChildren(QAction) == []


class TestTheDialogModule:
    def test_imports_against_the_qt_stubs(self):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.sample_library import dialog

        assert dialog.SampleLibraryDialog.__name__ == "SampleLibraryDialog"
        assert set(dialog._BADGE_RGB) == set(dialog.SampleStatus)
