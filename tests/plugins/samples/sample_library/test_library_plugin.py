"""The plugin shell: always there, never a card, and the host of the sample features.

The Sample Library is not a feature one switches on (ADR-040): each of its samples is an item
of Omnia's settings with a pane of its own (decision item 11), it adds nothing to Anki's menus, and hosts the sample features, which start with it on
the note types they are on for.
"""

from __future__ import annotations

import logging
import types

import pytest

from omnia.core.components.sections import SectionFacility
from omnia.core.registry import get_registered
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample_library import SampleLibraryFacility
from tests.plugins.samples.sample_library.library_fakes import FakeRepo


@pytest.fixture()
def window(monkeypatch):
    import aqt
    from aqt.qt import FakeMainWindow

    window = FakeMainWindow()
    monkeypatch.setattr(aqt, "mw", window, raising=False)
    return window


def _ctx(repo: FakeRepo, web: WebInjector, user_files=None):
    return types.SimpleNamespace(
        plugin_id="sample_library",
        config=repo,
        web=web,
        reload_self=lambda: None,
        paths=types.SimpleNamespace(user_files_dir=user_files),
        log=logging.getLogger("tests.sample_library"),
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
        assert get_registered()["sample_library"] is SampleLibraryFacility

    def test_always_on_with_no_window_of_its_own(self):
        plugin = SampleLibraryFacility()

        # No card and no switch: a stored [plugins.sample_library] enabled is read by nothing.
        assert isinstance(plugin, SectionFacility)
        assert not plugin.switchable
        # Its samples are panes of Omnia's settings window (gui/samples/sample_library/pane.py).
        assert not plugin.has_custom_config_dialog()
        assert [f.key for f in plugin.config_schema()] == ["guide_language"]

    def test_owns_the_sections_of_the_features_it_hosts(self):
        # So Sync offers [thread_view] with the library's settings.
        assert SampleLibraryFacility.config_sections() == (
            "sample_library",
            "thread_view",
        )


class TestHostingTheSampleFeatures:
    def test_enabling_starts_conversation_view_on_the_samples_note_type(
        self, window, interview_installed
    ):
        web = WebInjector()
        SampleLibraryFacility().on_enable(_ctx(FakeRepo(), web))

        assert "omnia-style-thread_view" in web.collect_js("question")

    def test_its_old_switch_stored_off_keeps_it_off_there(
        self, window, interview_installed
    ):
        web = WebInjector()
        repo = FakeRepo(enabled={"thread_view": False})
        SampleLibraryFacility().on_enable(_ctx(repo, web))

        assert web.collect_js("question") == ""

    def test_disabling_stops_every_feature(self, window, interview_installed):
        web = WebInjector()
        plugin = SampleLibraryFacility()
        plugin.on_enable(_ctx(FakeRepo(), web))

        plugin.on_disable(_ctx(FakeRepo(), web))

        assert web.collect_js("question") == ""
        assert web._router.dispatch("omnia:thread_view:load:1", None) == (False, None)


class TestNoMenuEntry:
    def test_enabling_and_disabling_touch_no_menu(self, window, interview_installed):
        from aqt.qt import QAction

        plugin = SampleLibraryFacility()
        plugin.on_enable(_ctx(FakeRepo(), WebInjector()))

        assert window.findChildren(QAction) == []

        plugin.on_disable(_ctx(FakeRepo(), WebInjector()))

        assert window.findChildren(QAction) == []


class TestTheStudyGuidesAreOffered:
    def test_offered_while_it_runs_and_withdrawn_when_it_stops(
        self, window, interview_installed
    ):
        from omnia.core.components import services
        from omnia.plugins.samples.sample_library.publishing.guide_shelf import (
            SampleGuideShelf,
        )

        plugin = SampleLibraryFacility()
        plugin.on_enable(_ctx(FakeRepo(), WebInjector()))

        assert isinstance(services.lookup("sample_library.guides"), SampleGuideShelf)

        plugin.on_disable(_ctx(FakeRepo(), WebInjector()))

        assert services.lookup("sample_library.guides") is None


class TestTheToolRecordsAreReconciledOnStart:
    def test_a_tool_equal_to_the_shipped_text_is_recorded(
        self, window, interview_installed, tmp_path
    ):
        from omnia.plugins.samples.sample_library.catalog import SampleCatalog
        from omnia.plugins.samples.sample_library.install.ledger import (
            InstalledRecord,
            InstallLedger,
        )
        from omnia.plugins.samples.sample_library.install.tools import fingerprint

        sample = SampleCatalog(SampleCatalog.default_root()).get("ankivocabulary")
        slug, text = next(iter(sample.tools.items()))
        repo = FakeRepo()
        stale = InstalledRecord("0.1", "AnkiVocabulary", {slug: "stale"})
        InstallLedger(repo).save("ankivocabulary", stale)
        (tmp_path / "tools").mkdir()
        (tmp_path / "tools" / f"{slug}.py").write_text(text, encoding="utf-8")

        SampleLibraryFacility().on_enable(_ctx(repo, WebInjector(), tmp_path))

        record = InstallLedger(repo).record("ankivocabulary")
        assert record.tools[slug] == fingerprint(text)
