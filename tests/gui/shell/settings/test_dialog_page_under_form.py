"""A feature whose pane draws a page of its own UNDER its form (Phrase Check).

Opening the pane answers both: the form's fields, and the page for the frame beneath them. The
window's Undo of a form save redraws the form, and of a save the page made, the page. No Qt: the
dialog is built with ``__new__`` over a stand-in manager and a real config repository.
"""

from __future__ import annotations

import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.components.config import ConfigLoader, ConfigRepository  # noqa: E402
from omnia.gui.shell.kit.embedded import EmbeddedFrames, EmbeddedPage  # noqa: E402
from omnia.gui.shell.settings.dialog import SettingsDialog  # noqa: E402
from omnia.gui.shell.settings.form.undo import SettingsUndo  # noqa: E402
from omnia.gui.shell.settings.ops import PanePages  # noqa: E402
from omnia.gui.shell.settings.page.entries import FeatureModel  # noqa: E402
from omnia.gui.shell.settings.page.panes import Panes  # noqa: E402
from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin  # noqa: E402
from tests.conftest import FakeHost  # noqa: E402


class _Page(EmbeddedPage):
    def __init__(self, host) -> None:
        self.host = host

    def html(self) -> str:
        return "<html><head></head><body>rules</body></html>"

    def ops(self):
        return {}


@pytest.fixture
def repo(config_dir) -> ConfigRepository:
    return ConfigRepository(ConfigLoader(config_dir))


@pytest.fixture
def dialog(repo, monkeypatch):
    import aqt

    monkeypatch.setattr(
        aqt, "mw", types.SimpleNamespace(pm=types.SimpleNamespace(profile={}))
    )
    window = SettingsDialog.__new__(SettingsDialog)
    window._manager = FakeHost(
        lambda: [PhraseCheckPlugin()],
        config=repo,
        reload=lambda _id: None,
        provider_view=lambda _id: None,
    )
    window._pane = ""
    window._undo = SettingsUndo()
    window._samples = types.SimpleNamespace(sample_of_pane=lambda _id: None)
    window._push_card_state = lambda _plugin_id: None
    window.setWindowTitle = lambda _title: None
    window.eval_js = lambda _js: None
    window._frames = EmbeddedFrames(
        {"phrase_check": _Page}, eval_js=window.eval_js, parent_widget=lambda: window
    )
    window._pane_scripts = {}
    return window


class TestOpeningThePane:
    def test_phrase_check_and_grading_status_have_a_page_under_their_form(self):
        pages = PanePages(types.SimpleNamespace())

        assert set(pages.under_forms()) == {"phrase_check", "grading_status"}
        assert not set(pages.under_forms()) & set(pages.features())

    def test_it_answers_the_form_and_the_page_beneath(self, dialog):
        payload = dialog._on_open_pane({"id": "phrase_check"})

        assert "smart_notes_tool" in [field["key"] for field in payload["fields"]]
        assert "rules" in payload["embed"]

    def test_opened_again_the_frame_keeps_its_page(self, dialog):
        dialog._on_open_pane({"id": "phrase_check"})

        again = dialog._on_open_pane({"id": "phrase_check"})

        assert again["fields"] and "embed" not in again


class TestUndo:
    def test_undoing_a_form_save_redraws_the_form(self, dialog):
        dialog._on_save_config({"id": "phrase_check", "values": {"fixes_shown": 3}})

        answer = dialog._on_undo_config({})

        assert answer["id"] == "phrase_check" and answer["payload"]["fields"]


class TestTheMarkup:
    def test_the_form_then_a_frame_as_tall_as_its_page(self):
        feature = FeatureModel(
            id="phrase_check",
            name="Phrase Check",
            description="",
            tooltip="",
            enabled=True,
            active=True,
            configurable=True,
            page_below=True,
        )

        body = Panes._body_html(feature)

        assert body.index("omnia-config-fields") < body.index("omnia-embed-fit")
        assert 'data-embed="phrase_check"' in body


class TestAPageUnderASettingsTab:
    """Grading Status' order page: drawn under its tab, sent with the tabs, once (ADR-094)."""

    @staticmethod
    def _window(opened: list):
        from omnia.gui.shell.settings.ops.panes import PaneOps

        tab = types.SimpleNamespace(id="grading_status")
        other = types.SimpleNamespace(id="display_interval")
        pages = {"grading_status": "<html>order</html>"}

        def open_page(pane_id):
            opened.append(pane_id)
            return pages.pop(pane_id, None)

        window = types.SimpleNamespace(
            _frames=types.SimpleNamespace(
                has=lambda pane_id: pane_id == "grading_status",
                open=open_page,
                run=lambda *_a: None,
            ),
            _pane_scripts={},
            _sections=lambda: types.SimpleNamespace(tabs=lambda _c: (other, tab)),
            _sections_ops=types.SimpleNamespace(
                tab_payload=lambda plugin: {"id": plugin.id}
            ),
        )
        return PaneOps(window)

    def test_the_tabs_come_with_the_page_beneath_one_of_them(self):
        opened: list = []
        ops = self._window(opened)

        first = ops.settings_payload("Grading")
        again = ops.settings_payload("Grading")

        assert first == {
            "tabs": [{"id": "display_interval"}, {"id": "grading_status"}],
            "embeds": {"grading_status": "<html>order</html>"},
        }
        assert "embeds" not in again  # its frame keeps it
        assert opened == ["grading_status", "grading_status"]
