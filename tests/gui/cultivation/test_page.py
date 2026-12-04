"""Cultivation's page, drawn in its pane: cards pushed in, its ops, and letting go."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.cultivation.page import CultivationPage  # noqa: E402
from omnia.gui.embedded import FrameHost  # noqa: E402


class _Settings:
    def __init__(self, feed: Path) -> None:
        self._feed = feed

    def feed_path(self) -> Path:
        return self._feed


class _Plugin:
    """The plugin as the page uses it: listeners, refreshes, starting over."""

    def __init__(self, feed: Path) -> None:
        self.settings = _Settings(feed)
        self.listeners: list = []
        self.calls: list[str] = []

    def add_listener(self, listener) -> None:
        self.listeners.append(listener)

    def remove_listener(self, listener) -> None:
        self.listeners.remove(listener)

    def refresh_anki(self) -> None:
        self.calls.append("anki")

    def refresh_dsa(self) -> dict:
        self.calls.append("dsa")
        return {}

    def start_over(self) -> None:
        self.calls.append("start over")


@pytest.fixture
def setup(tmp_path):
    pushed: list[str] = []
    plugin = _Plugin(tmp_path / "feed.json")
    host = FrameHost(
        eval_js=pushed.append, set_html=lambda html: None, parent_widget=lambda: None
    )
    return CultivationPage(plugin, host), plugin, pushed


class TestThePage:
    def test_a_card_the_plugin_computes_is_pushed_into_the_page(self, setup):
        _page, plugin, pushed = setup

        plugin.listeners[0]("anki", {"level": 3})

        assert pushed == [
            'window.cultivation && window.cultivation.update("anki", {"level": 3})'
        ]

    def test_refresh_recomputes_both_cards(self, setup):
        page, plugin, _ = setup

        assert page.ops()["refresh"]({}) is True
        assert plugin.calls == ["anki", "dsa"]

    def test_poll_recomputes_dsa_only_when_its_feed_changed(self, setup, tmp_path):
        page, plugin, _ = setup
        page.ops()["refresh"]({})
        plugin.calls.clear()

        assert page.ops()["poll"]({}) is False
        (tmp_path / "feed.json").write_text("{}")
        assert page.ops()["poll"]({}) is True
        assert plugin.calls == ["dsa"]

    def test_start_over_redraws_both_cards(self, setup):
        page, plugin, _ = setup

        page.ops()["start_over"]({})

        assert plugin.calls == ["start over", "anki", "dsa"]

    def test_closing_it_stops_the_plugin_telling_it(self, setup):
        page, plugin, _ = setup

        page.close()

        assert plugin.listeners == []
