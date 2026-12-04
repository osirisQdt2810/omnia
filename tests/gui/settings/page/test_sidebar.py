"""Tests for the settings window's sidebar."""

from __future__ import annotations

import re

from omnia.core import i18n
from omnia.gui.settings.page import Sidebar, category_models
from tests.gui.settings.page.fixtures import feature


def _sidebar(current: str = "", **features) -> str:
    groups = [
        (
            "Reviewing",
            [
                feature("auto_flip", name="Auto Flip", enabled=True, active=True),
                feature("audio_speed", name="Audio Speed"),
            ],
        ),
        ("AI", [feature("smart_notes", name="Smart Notes", enabled=True)]),
    ]
    return Sidebar(category_models(groups), current=current).html()


class TestTheSidebar:
    def test_overview_comes_first_then_every_feature_grouped(self):
        html = _sidebar()
        order = re.findall(r'data-pane="([^"]*)"', html)

        assert order == ["", "auto_flip", "audio_speed", "smart_notes"]
        assert html.index(">Reviewing<") < html.index(">AI<")

    def test_the_overview_is_marked_on_the_overview(self):
        html = _sidebar()

        assert 'data-pane="" data-hue="grey" aria-current="page"' in html
        assert html.count('aria-current="page"') == 1

    def test_the_open_pane_is_marked(self):
        html = _sidebar(current="audio_speed")

        assert re.search(r'data-pane="audio_speed"[^>]*aria-current="page"', html)
        assert html.count('aria-current="page"') == 1

    def test_each_feature_wears_its_own_hue_and_icon(self):
        html = _sidebar()

        assert 'data-pane="auto_flip" data-hue="indigo"' in html
        assert 'data-pane="smart_notes" data-hue="violet"' in html

    def test_a_dot_says_on_off_or_failed(self):
        html = _sidebar()

        assert 'data-id="auto_flip" data-state="on"' in html
        assert 'data-id="audio_speed" data-state="off"' in html
        # Switched on but not running: the alert mark, not the green dot.
        assert 'data-id="smart_notes" data-state="failed"' in html

    def test_a_categorys_window_follows_its_features_and_names_its_category(self):
        html = _sidebar()

        assert 'data-action="ai-settings" data-for="AI"' in html
        assert html.index('data-pane="smart_notes"') < html.index(
            'data-action="ai-settings"'
        )

    def test_omnias_own_windows_close_the_list(self):
        html = _sidebar()

        assert 'data-action="sync"' in html
        assert html.index('data-action="ai-settings"') < html.index(
            'data-action="sync"'
        )

    def test_a_window_entry_never_claims_a_pane(self):
        # The page opens a pane for `data-pane`; a window wearing it would open nothing.
        for item in re.findall(r"<button[^>]*data-action=[^>]*>", _sidebar()):
            assert "data-pane" not in item

    def test_the_search_box_and_the_language_switch_are_in_it(self):
        html = _sidebar()

        assert 'id="omnia-search"' in html
        assert 'placeholder="Search settings"' in html
        assert html.index('id="omnia-search"') < html.index('data-op="set-language"')

    def test_the_language_the_page_is_in_is_pressed(self):
        i18n.set_language("vi")
        html = _sidebar()

        assert 'data-lang="vi" aria-pressed="true"' in html
        assert 'data-lang="en" aria-pressed="false"' in html
        assert "Tổng quan" in html

    def test_no_native_tooltip_and_no_button_inside_a_button(self):
        html = _sidebar()

        assert 'title="' not in html
        for item in re.findall(r"<button.*?</button>", html, re.S):
            assert "<button" not in item[len("<button") :]

    def test_names_are_escaped(self):
        groups = [("<b>G</b>", [feature("x", name="<i>N</i>")])]
        html = Sidebar(category_models(groups)).html()

        assert "<b>G</b>" not in html and "<i>N</i>" not in html
        assert "&lt;i&gt;N&lt;/i&gt;" in html
