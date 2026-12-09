"""The Clippers page: what it answers, what it writes, and that it draws in both languages.

The page is built over fakes: the config (Word Lookup's section), Smart Notes' synced store and
the frame around it. Qt is not built; the document is.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.language import i18n  # noqa: E402
from omnia.gui.shell.clippers import ClippersPage  # noqa: E402
from omnia.gui.shell.clippers import document  # noqa: E402
from omnia.gui.shell.clippers.installs import ClipperInstalls  # noqa: E402
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402
from omnia.plugins.general.word_lookup.config import (  # noqa: E402
    DESKTOP_CLIPPER,
    WEB_CLIPPER,
    WordLookupSettings,
)
from omnia.plugins.intelligence.smart_notes.config import (  # noqa: E402
    SmartNotesSettings,
)


def _baked(html: str) -> dict[str, Any]:
    """The payload the page was drawn with (``window.__CLIPPERS``)."""
    start = html.index("window.__CLIPPERS = ") + len("window.__CLIPPERS = ")
    return json.loads(html[start : html.index(";</script>", start)])


class _Repo:
    def __init__(self) -> None:
        self.section: dict[str, Any] = {"port": 8766}

    def feature_settings(self, _id: str) -> WordLookupSettings:
        return WordLookupSettings.parse_obj(self.section)

    def update_section(self, _id: str, values: dict[str, Any]) -> None:
        self.section.update(values)


class _Store:
    """Smart Notes' synced settings, kept as the dict the collection would hold."""

    def __init__(self, raw: dict[str, Any] | None = None) -> None:
        self.raw = raw or {}

    def load(self) -> SmartNotesSettings:
        return SmartNotesSettings.parse_obj(self.raw)

    def save(self, settings: SmartNotesSettings) -> None:
        self.raw = settings.dict()


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setattr(ClipperInstalls, "status_counts", staticmethod(lambda: {}))
    pushed: list[str] = []
    opened: list[tuple[str, str]] = []
    host = FrameHost(
        eval_js=pushed.append,
        set_html=lambda _html: None,
        parent_widget=lambda: None,
        open_pane=lambda pane, script: opened.append((pane, script)),
    )
    store = _Store({"auto_generate_integrations": {"phone_clipper": True}})
    built = ClippersPage(
        _Repo(), host, is_active=lambda id_: id_ == "smart_notes", store=store
    )
    built.pushed, built.opened, built.store = pushed, opened, store  # type: ignore[attr-defined]
    return built


class TestItsOps:
    def test_it_answers_every_op_its_script_sends(self, page):
        script = document.read_asset(document.__file__, "web", "page.js")
        sent = set(re.findall(r'send\("([a-z_]+)"', script))

        assert sent and sent <= set(page.ops())

    def test_a_clippers_toggle_is_merged_into_smart_notes_settings(self, page):
        answer = page.ops()["set_autogen"]({"key": WEB_CLIPPER, "on": True})

        toggles = page.store.load().auto_generate_integrations
        assert answer == {"saved": True}
        # A clipper this build does not know keeps its value (ADR-010).
        assert toggles == {"phone_clipper": True, WEB_CLIPPER: True}

    def test_an_unknown_clipper_is_refused(self, page):
        answer = page.ops()["set_autogen"]({"key": "nope", "on": True})

        assert answer == {"saved": False}
        assert "nope" not in page.store.load().auto_generate_integrations

    def test_discarding_an_unfilled_clip_is_smart_notes_setting(self, page):
        page.ops()["set_discard"]({"on": False})

        assert page.store.load().discard_unfilled_clips is False

    def test_only_the_features_a_clipper_uses_are_opened(self, page):
        page.ops()["open_feature"]({"id": "phrase_check"})
        page.ops()["open_feature"]({"id": "auto_flip"})

        assert page.opened == [("phrase_check", "")]

    def test_the_port_is_applied_through_the_service(self, page):
        answer = page.ops()["apply_port"]({"port": "9100"})

        assert answer["saved"] is True
        assert page.payload()["service"] == {"port": 9100, "state": "stopped"}

    def test_shown_again_it_is_drawn_from_what_is_stored_now(self, page):
        page.ops()["set_autogen"]({"key": DESKTOP_CLIPPER, "on": True})

        page.shown()

        (push,) = page.pushed
        assert push.startswith("window.clippers && window.clippers.update(")
        payload = json.loads(push[push.index("(", 30) + 1 : push.rindex(")")])
        desktop = next(c for c in payload["clippers"] if c["key"] == DESKTOP_CLIPPER)
        assert desktop["autogen"] is True
        assert payload["features"]["smart_notes"] is True


class TestItDraws:
    def test_in_english(self, page):
        html = page.html()

        assert "Connection service" in html and "Notes from the clippers" in html
        assert 'window.__OMNIA_LANG = "en"' in html
        web = _baked(html)["clippers"][0]
        assert web["lookup"].startswith("Searches the whole collection")

    def test_in_vietnamese(self, page):
        i18n.set_language("vi")

        html = page.html()

        assert 'window.__OMNIA_LANG = "vi"' in html
        web = _baked(html)["clippers"][0]
        assert web["lookup"].startswith("Tìm trong cả bộ sưu tập")
        assert web["about"] == "Tiện ích Chrome, cho mọi trang web."
        assert 'data-vi="Dịch vụ kết nối"' in html
