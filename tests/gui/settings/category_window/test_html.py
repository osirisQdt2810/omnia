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
            r'data-tab="\w+" data-hue="\w+" aria-controls="omnia-panel-\w+" '
            r'aria-selected="(\w+)"',
            _page(),
        )

        assert tabs == [("display_interval", "true"), ("grading_status", "false")]

    def test_only_the_first_panel_shows_until_another_tab_is_picked(self):
        page = _page()

        assert re.search(r'id="omnia-panel-display_interval"[^>]*data-hue="\w+">', page)
        assert re.search(
            r'id="omnia-panel-grading_status"[^>]*data-hue="\w+" hidden>', page
        )

    def test_a_section_whose_guide_ships_offers_details(self):
        page = _page()
        shown = page[page.index('id="omnia-panel-display_interval"') :]
        hidden = page[page.index('id="omnia-panel-grading_status"') :]

        assert 'class="omnia-guide" data-id="display_interval"' in shown
        assert 'class="omnia-guide"' not in hidden[: hidden.index("</section>")]


class TestThePage:
    def test_it_wears_the_category_and_each_section_its_own_hue(self):
        page = _page()

        assert '<h1 class="omnia-title">Grading settings</h1>' in page
        assert re.search(r'id="omnia-tab-display_interval" [^>]*data-hue="coral"', page)
        assert re.search(r'id="omnia-tab-grading_status" [^>]*data-hue="sky"', page)
        assert re.search(
            r'id="omnia-panel-display_interval" [^>]*data-hue="coral"', page
        )
        # Each tab and each panel's intro wears its section's icon tile.
        assert page.count('class="omnia-tab-ico"') == 2
        assert page.count('class="omnia-tab-intro-ico"') == 2

    def test_the_category_gradient_is_gone(self):
        page = _page()

        assert "--cat-from" not in page and "--cat-to" not in page

    def test_each_sections_preview_is_on_the_page(self):
        page = _page()

        assert 'registerPreview("display_interval"' in page
        assert 'registerPreview("grading_status"' in page
        assert ".omnia-di {" in page and ".omnia-gs {" in page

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
            "05-preview.js",
        ]
        assert set(settings_html.FORM_JS_PARTS) <= set(settings_html._PAGE_JS_PARTS)
