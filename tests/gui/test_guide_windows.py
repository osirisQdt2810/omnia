"""One guide window per feature, for whichever window opened it (``gui/guides/windows.py``)."""

from __future__ import annotations

import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.gui.guides.dialog as guide_dialog  # noqa: E402
from omnia.gui.guides.catalog import GuideCatalog  # noqa: E402
from omnia.gui.guides.windows import GuideWindows  # noqa: E402


class _Window:
    def __init__(self) -> None:
        self.raised = 0
        self._finished: list = []
        self.finished = types.SimpleNamespace(connect=self._finished.append)

    def raise_(self) -> None:
        self.raised += 1

    def activateWindow(self) -> None:
        pass

    def close(self) -> None:
        for slot in self._finished:
            slot(0)


class _Plugin:
    id = "voice_answer"
    name = "Voice Answer"
    guide = "voice-answer"
    usage = ""


@pytest.fixture
def opened(monkeypatch):
    calls: list = []

    def fake_open(plugin, repo, parent=None, catalog=None, on_language=None):
        window = _Window()
        calls.append(
            types.SimpleNamespace(
                plugin=plugin,
                repo=repo,
                parent=parent,
                catalog=catalog,
                on_language=on_language,
                window=window,
            )
        )
        return window

    monkeypatch.setattr(guide_dialog, "open_plugin_guide", fake_open)
    return calls


class TestGuideWindows:
    def test_it_opens_one_window_and_raises_it_on_a_second_press(self, opened):
        windows = GuideWindows("repo")

        windows.show(_Plugin, "parent")
        windows.show(_Plugin, "parent")

        assert len(opened) == 1
        assert opened[0].window.raised == 1

    def test_a_closed_window_is_forgotten(self, opened):
        windows = GuideWindows("repo")
        windows.show(_Plugin)

        opened[0].window.close()
        windows.show(_Plugin)

        assert len(opened) == 2

    def test_the_opener_hears_a_language_switch_and_shares_its_catalog(self, opened):
        def redraw() -> None:
            pass

        catalog = GuideCatalog(GuideCatalog.default_root())
        windows = GuideWindows("repo", catalog=catalog, on_language=redraw)

        windows.show(_Plugin, "parent")

        call = opened[0]
        assert (call.plugin, call.repo, call.parent) == (_Plugin, "repo", "parent")
        assert call.catalog is catalog and call.on_language is redraw

    def test_without_a_catalog_it_reads_the_shipped_guides(self):
        assert GuideWindows("repo").catalog.has("voice-answer")

    def test_a_guide_that_cannot_open_is_not_remembered(self, monkeypatch):
        calls: list = []
        monkeypatch.setattr(
            guide_dialog, "open_plugin_guide", lambda *a, **k: calls.append(1)
        )
        windows = GuideWindows("repo")

        windows.show(_Plugin)
        windows.show(_Plugin)

        assert len(calls) == 2
