"""A feature's guide is answered to its pane as tabs; no window opens (decision item 15).

No Qt: the dialog is built with ``__new__`` over a stand-in manager and a guide catalog built
under ``tmp_path``.
"""

from __future__ import annotations

import types
from pathlib import Path

import pytest
from pydantic import BaseModel

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.language.guides import GuideCatalog  # noqa: E402
from omnia.gui.shell.settings.dialog import HANDLERS, SettingsDialog  # noqa: E402
from tests.conftest import FakeHost  # noqa: E402


class _Plugin:
    id = "auto_flip"
    name = "Auto Flip"
    guide = "auto-flip"


class _NoGuide:
    id = "x"
    name = "X"
    guide = ""


class _AutoFlipSettings(BaseModel):
    delay_seconds: float = 5.0


def _stored_settings(plugin_id: str):
    """The learner's settings: Auto Flip's delay changed to 8 s."""
    return _AutoFlipSettings(delay_seconds=8) if plugin_id == "auto_flip" else None


@pytest.fixture
def dialog(tmp_path: Path):
    folder = tmp_path / "auto-flip"
    folder.mkdir()
    (folder / "README.md").write_text(
        "# Auto Flip\n\nLead.\n\n## What it does\n\nFlips.\n\n## Where\n\n"
        "See [AI settings](../ai-settings/README.md) or [the web](https://example.com).\n",
        encoding="utf-8",
    )
    (folder / "README.vi.md").write_text(
        "# Auto Flip\n\n## Tác dụng\n\nLật.\n\n## Ở đâu\n\nĐây.\n", encoding="utf-8"
    )
    (tmp_path / "ai-settings").mkdir()
    (tmp_path / "ai-settings" / "README.md").write_text(
        "# AI settings\n\n## Keys\n\nK.\n"
    )
    window = SettingsDialog.__new__(SettingsDialog)
    window._manager = FakeHost(
        lambda: [_Plugin(), _NoGuide()],
        config=types.SimpleNamespace(feature_settings=_stored_settings),
    )
    window._guide_catalog = GuideCatalog(tmp_path)
    window._samples = types.SimpleNamespace(
        sample=lambda _id: None,
        sample_of_pane=lambda _id: None,
        feature=lambda _id: None,
    )
    window.pushed = []
    window.eval_js = window.pushed.append
    return window


class TestTheGuideOp:
    def test_it_is_routed(self):
        assert HANDLERS["guide"] == "_on_guide"
        assert HANDLERS["guide-link"] == "_on_guide_link"

    def test_the_guide_link_answers_the_guide_as_tabs_and_opens_no_window(
        self, dialog, monkeypatch
    ):
        opened: list = []
        import omnia.gui.shell.guides.dialog as guide_window

        monkeypatch.setattr(
            guide_window, "open_plugin_guide", lambda *a, **k: opened.append(a)
        )

        guide = dialog._on_guide({"id": "auto_flip"})

        assert guide["id"] == "auto_flip" and guide["name"] == "Auto Flip"
        assert [tab["title"] for tab in guide["tabs"]] == ["What it does", "Where"]
        assert guide["tabs"][0]["html"] == "<p>Lead.</p><p>Flips.</p>"
        assert opened == []
        assert not hasattr(dialog, "_guides")

    def test_it_is_in_omnias_language(self, dialog):
        from omnia.core.language import i18n

        i18n.set_language("vi")

        guide = dialog._on_guide({"id": "auto_flip"})

        assert [tab["title"] for tab in guide["tabs"]] == ["Tác dụng", "Ở đâu"]

    @pytest.mark.parametrize("plugin_id", ["x", "gone", ""])
    def test_a_feature_without_a_guide_answers_nothing(self, dialog, plugin_id):
        assert dialog._on_guide({"id": plugin_id}) == {}


class TestALinkInAGuide:
    @pytest.mark.parametrize(("pane", "name"), [("settings:AI", "AI settings")])
    def test_a_pane_that_is_not_a_features_reads_the_guide_its_look_names(
        self, dialog, pane, name
    ):
        """The AI settings, Sync and Samples panes had no Guide although their guides ship."""
        guide = dialog._on_guide({"id": pane})

        assert (guide["id"], guide["name"]) == (pane, name)
        assert [tab["title"] for tab in guide["tabs"]] == ["Keys"]

    def test_a_pane_whose_guide_does_not_ship_answers_nothing(self, dialog):
        assert dialog._on_guide({"id": "omnia:sync"}) == {}

    def test_another_guide_page_is_answered_to_draw_in_place(self, dialog):
        page = dialog._on_guide_link(
            {"path": "auto-flip/README.md", "href": "../ai-settings/README.md"}
        )

        assert page["path"] == "ai-settings/README.md"
        assert [tab["title"] for tab in page["tabs"]] == ["Keys"]

    def test_a_web_link_opens_in_the_browser(self, dialog, monkeypatch):
        opened: list = []
        monkeypatch.setattr(
            "omnia.core.system.anki_compat.open_external_url", opened.append
        )

        # The root conftest's QTimer runs its closure inline.
        answer = dialog._on_guide_link(
            {"path": "auto-flip/README.md", "href": "https://example.com"}
        )

        assert answer == {}
        assert opened == ["https://example.com"]

    def test_a_page_is_read_again_by_its_path_in_the_language_now(self, dialog):
        from omnia.core.language import i18n

        assert HANDLERS["guide-page"] == "_on_guide_page"
        i18n.set_language("vi")

        page = dialog._on_guide_page({"path": "auto-flip/README.md"})

        assert page["path"] == "auto-flip/README.md"
        assert [tab["title"] for tab in page["tabs"]] == ["Tác dụng", "Ở đâu"]

    @pytest.mark.parametrize("path", ["../outside.md", "gone/README.md", "", None])
    def test_a_page_that_cannot_be_read_again_answers_nothing(self, dialog, path):
        assert dialog._on_guide_page({"path": path}) == {}

    @pytest.mark.parametrize(
        "data",
        [
            {"path": "auto-flip/README.md", "href": "../../secret.md"},
            {"path": "auto-flip/README.md", "href": "javascript:alert(1)"},
            {"path": "../outside.md", "href": "x.md"},
            {},
        ],
    )
    def test_anything_else_goes_nowhere(self, dialog, data):
        assert dialog._on_guide_link(data) == {}


class TestAFramedPagesGuideLink:
    def test_it_puts_the_features_pane_and_guide_on_screen(self, dialog):
        dialog._guide_ops.show_guide("phrase_check")

        assert dialog.pushed == ['window.omniaSettings.showGuide("phrase_check");']

    def test_a_framed_pages_term_is_read_over_its_pane(self, dialog):
        dialog._guide_ops.show_guide_link(
            "word_mastery", "memory-stages/README.md", "../glossary/README.md#stage"
        )

        assert dialog.pushed == [
            'window.omniaSettings.showGuideLink("word_mastery", '
            '"memory-stages/README.md", "../glossary/README.md#stage");'
        ]


class TestYourValueInAGuide:
    def test_a_default_the_learner_changed_shows_their_value(self, dialog, tmp_path):
        (tmp_path / "auto-flip" / "README.md").write_text(
            "# Auto Flip\n\n## What it does\n\nFlips after **Delay** (5 s by default)"
            "<!-- setting: auto_flip.delay_seconds -->.\n",
            encoding="utf-8",
        )

        guide = dialog._on_guide({"id": "auto_flip"})

        assert "(5 s by default) (yours: 8 s)." in guide["tabs"][0]["html"]
