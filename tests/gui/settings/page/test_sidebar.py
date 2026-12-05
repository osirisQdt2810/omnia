"""Tests for the settings window's sidebar."""

from __future__ import annotations

import re

from omnia.core import i18n
from omnia.gui.settings.page import Sidebar, category_models
from tests.gui.settings.page.fixtures import feature, sample, section_tab


def _sidebar(current: str = "", **features) -> str:
    groups = [
        (
            "Reviewing",
            [
                feature("auto_flip", name="Auto Flip", enabled=True, active=True),
                feature("audio_speed", name="Audio Speed"),
            ],
        ),
        ("Grading", [feature("typed_accuracy", name="Typing Accuracy")]),
        ("AI", [feature("smart_notes", name="Smart Notes", enabled=True)]),
    ]
    tabs = {"Grading": [section_tab("display_interval")]}
    return Sidebar(category_models(groups, settings_tabs=tabs), current=current).html()


class TestTheSidebar:
    def test_each_sample_is_an_item_under_its_category(self):
        categories = category_models(
            [("Reviewing", [feature("auto_flip", name="Auto Flip")])],
            order=("Reviewing", "Samples & study"),
            samples=[sample("vocab", title="AnkiVocabulary"), sample("quiz")],
        )
        html = Sidebar(categories, current="sample:vocab").html()
        order = re.findall(r'class="omnia-nav"[^>]*data-pane="([^"]*)"', html)

        assert order == ["", "auto_flip", "sample:vocab", "sample:quiz"]
        assert html.index(">Samples &amp; study<") < html.index("sample:vocab")
        item = html[html.index('data-pane="sample:vocab"') :].split("</button>", 1)[0]
        assert 'aria-current="page"' in item and ">AnkiVocabulary<" in item
        assert "omnia-nav-state" not in item  # no switch, so no dot

    def test_a_sample_being_prepared_is_not_an_item(self):
        categories = category_models(
            [("Reviewing", [feature("auto_flip", name="Auto Flip")])],
            order=("Reviewing", "Samples & study"),
            samples=[sample("vocab"), sample("draft", hidden=True)],
        )
        html = Sidebar(categories).html()

        assert "sample:vocab" in html and "sample:draft" not in html

    def test_a_category_of_samples_being_prepared_only_is_not_drawn(self):
        categories = category_models(
            [("Reviewing", [feature("auto_flip", name="Auto Flip")])],
            order=("Reviewing", "Samples & study"),
            samples=[sample("draft", hidden=True)],
        )
        html = Sidebar(categories).html()

        assert "Samples &amp; study" not in html and "sample:draft" not in html

    def test_overview_comes_first_then_every_feature_grouped(self):
        html = _sidebar()
        order = re.findall(r'class="omnia-nav"[^>]*data-pane="([^"]*)"', html)

        assert order == [
            "",
            "auto_flip",
            "audio_speed",
            "typed_accuracy",
            "smart_notes",
        ]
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

    def test_it_lists_features_only_never_a_categorys_settings(self):
        items = re.findall(r'<button type="button" class="omnia-nav"[^>]*>', _sidebar())

        assert not [item for item in items if "settings:" in item]

    def test_a_categorys_settings_are_a_gear_at_the_far_left_of_its_heading(self):
        html = _sidebar()
        head = html[html.index('data-pane="settings:Grading"') - 200 :]
        head = head[head.index('<div class="omnia-side-head">') :]

        assert head.index('data-pane="settings:Grading"') < head.index(">Grading<")
        assert 'aria-label="Grading settings"' in head
        assert (
            '<span class="omnia-side-tip" aria-hidden="true">Grading settings</span>'
            in head
        )
        assert 'data-pane="settings:AI" aria-label="AI settings"' in html

    def test_a_category_without_settings_has_no_gear(self):
        html = _sidebar()
        head = html[
            html.rindex('<div class="omnia-side-head">', 0, html.index(">Reviewing<")) :
        ]

        assert head.index(">Reviewing<") < head.index("</div>")
        assert "omnia-side-settings" not in head[: head.index(">Reviewing<")]

    def test_an_open_settings_pane_marks_its_gear(self):
        html = _sidebar(current="settings:Grading")

        assert re.search(r'data-pane="settings:Grading"[^>]*aria-current="page"', html)
        assert html.count('aria-current="page"') == 1

    def test_sync_is_a_button_on_omnias_own_row(self):
        html = _sidebar()
        brand = html[
            html.index('<div class="omnia-brand">') : html.index('class="omnia-search"')
        ]

        assert 'data-pane="omnia:sync" data-job="sync" aria-label="Sync"' in brand
        assert brand.index(">Omnia<") < brand.index('data-pane="omnia:sync"')
        assert '<span class="omnia-action-tip" role="status"></span>' in brand
        assert "data-action" not in brand  # a pane, never a window

    def test_an_open_sync_pane_marks_its_button(self):
        html = _sidebar(current="omnia:sync")

        assert re.search(r'data-pane="omnia:sync"[^>]*aria-current="page"', html)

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
