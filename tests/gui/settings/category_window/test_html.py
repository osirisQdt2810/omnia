"""The window's page: one tab per section, each drawn by the settings page's own form."""

from __future__ import annotations

import re

from omnia.core import i18n
from omnia.gui.settings import html as settings_html
from omnia.gui.settings.category_window.html import (
    build_category_settings_html,
    window_heading,
)
from omnia.gui.settings.category_window.sections import CategorySettings
from omnia.plugins.display_interval import DisplayIntervalPlugin
from omnia.plugins.grading_status import GradingStatusPlugin


def _tabs(guide: bool = True) -> list[dict]:
    return [
        CategorySettings.tab_payload(DisplayIntervalPlugin(), {}, has_guide=guide),
        CategorySettings.tab_payload(GradingStatusPlugin(), {}, has_guide=False),
    ]


def _page(**kwargs) -> str:
    base = {"category": "Grading", "tabs": _tabs(), "dark": False}
    base.update(kwargs)
    return build_category_settings_html(**base)


class TestTheTabs:
    def test_one_tab_per_section_the_first_one_selected(self):
        tabs = re.findall(
            r'<button type="button" class="omnia-tab" role="tab" id="omnia-tab-(\w+)" '
            r'data-tab="\w+" aria-controls="omnia-panel-\w+" aria-selected="(\w+)"',
            _page(),
        )

        assert tabs == [("display_interval", "true"), ("grading_status", "false")]

    def test_only_the_first_panel_shows_until_another_tab_is_picked(self):
        page = _page()

        assert re.search(r'id="omnia-panel-display_interval"[^>]*data-tab="\w+">', page)
        assert re.search(
            r'id="omnia-panel-grading_status"[^>]*data-tab="\w+" hidden>', page
        )

    def test_a_section_whose_guide_ships_offers_details(self):
        page = _page()
        shown = page[page.index('id="omnia-panel-display_interval"') :]
        hidden = page[page.index('id="omnia-panel-grading_status"') :]

        assert 'class="omnia-guide" data-id="display_interval"' in shown
        assert 'class="omnia-guide"' not in hidden[: hidden.index("</section>")]


class TestThePage:
    def test_it_wears_the_category_and_its_colour(self):
        page = _page(accent=("#10b981", "#22d3ee"))

        assert '<h1 class="omnia-title">Grading settings</h1>' in page
        assert 'style="--cat-from: #10b981; --cat-to: #22d3ee"' in page

    def test_the_heading_follows_the_language(self):
        i18n.set_language("vi")

        assert window_heading("Chấm điểm") == "Cài đặt: Chấm điểm"

    def test_the_tabs_are_drawn_by_the_settings_pages_own_form(self):
        page = _page()

        for piece in (
            "function buildForm(",
            "function fieldRow(",
            "function bandsControl(",
        ):
            assert piece in page
        assert "window.__OMNIA_TABS = " in page
        assert 'send("save-sections"' in page

    def test_it_is_built_on_the_settings_pages_sheet(self):
        assert ".omnia-field {" in _page() and ".omnia-tab {" in _page()

    def test_it_is_drawn_on_omnias_tokens_before_either_sheet(self):
        page = _page()

        assert (
            page.index("--canvas:")
            < page.index(".omnia-field {")
            < page.index(".omnia-tab {")
        )

    def test_the_form_pieces_are_the_settings_pages_own(self):
        # One list, so the page and the window cannot draw a field differently.
        assert settings_html.FORM_JS_PARTS == [
            "03-controls.js",
            "04-bands.js",
            "04-map.js",
            "05-form.js",
            "05-apply.js",
        ]
        assert set(settings_html.FORM_JS_PARTS) <= set(settings_html._PAGE_JS_PARTS)
