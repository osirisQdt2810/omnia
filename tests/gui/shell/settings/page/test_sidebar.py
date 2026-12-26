"""Tests for the settings window's sidebar."""

from __future__ import annotations

import re
from dataclasses import replace

from omnia.core.language import i18n
from omnia.gui.shell.settings.categories import category_order
from omnia.gui.shell.settings.page import Sidebar, category_models
from tests.gui.shell.settings.page.fixtures import (
    feature,
    sample,
    sample_feature,
    section_tab,
)


def _sidebar(current: str = "", **features) -> str:
    groups = [
        (
            "Reviewing",
            [
                feature("auto_flip", name="Auto Flip", enabled=True, active=True),
                feature("audio_speed", name="Audio Speed"),
            ],
        ),
        ("Grading", [feature("answer_grading", name="Answer Grading")]),
        ("AI", [feature("smart_notes", name="Smart Notes", enabled=True)]),
    ]
    tabs = {"Grading": [section_tab("display_interval")]}
    return Sidebar(category_models(groups, settings_tabs=tabs), current=current).html()


def _samples_sidebar(current: str = "", open_sample: str = "", features=True) -> str:
    categories = category_models(
        [("Reviewing", [feature("auto_flip", name="Auto Flip")])],
        order=("Reviewing", "Samples & study"),
        samples=[
            sample("vocab", title="AnkiVocabulary"),
            sample("quiz", title="Learning Quiz"),
            sample("draft", title="Draft", hidden=True),
        ],
        sample_features=[sample_feature()] if features else [],
    )
    return Sidebar(categories, current=current, open_sample=open_sample).html()


def _child(html: str, pane: str) -> str:
    return re.search(rf'<button [^>]*data-pane="{pane}"[^>]*>', html).group(0)


class TestTheSamples:
    """One Samples item, the sample open nested under it, Features on the heading."""

    def test_the_category_lists_one_samples_item_whatever_the_number(self):
        html = _samples_sidebar()
        order = re.findall(r'class="omnia-nav"[^>]*data-pane="([^"]*)"', html)

        assert order == ["", "auto_flip", "samples:library"]
        assert html.index(">Samples &amp; study<") < html.index("samples:library")
        item = html[html.index('data-pane="samples:library"') :].split("</button>")[0]
        assert ">Samples<" in item and "omnia-nav-state" not in item

    def test_every_sample_has_a_nested_item_hidden_unless_open(self):
        html = _samples_sidebar()
        children = re.findall(
            r'<button [^>]*class="omnia-nav omnia-nav-child"[^>]*>', html
        )

        assert [re.search(r'data-pane="([^"]+)"', c).group(1) for c in children] == [
            "sample:vocab",
            "sample:quiz",
            "sample:draft",
        ]
        assert all(child.endswith(" hidden>") for child in children)
        group = html[html.index('class="omnia-nav-children"') :]
        assert group.startswith(
            'class="omnia-nav-children" role="group" aria-label="Samples"'
        )

    def test_the_open_sample_is_shown_nested_and_marked(self):
        html = _samples_sidebar(current="sample:quiz")

        child = _child(html, "sample:quiz")
        assert 'aria-current="page"' in child and not child.endswith(" hidden>")
        assert _child(html, "sample:vocab").endswith(" hidden>")
        assert html.count('aria-current="page"') == 1

    def test_a_bundles_members_come_after_it_each_inside_it(self):
        member = replace(sample("a_member"), part_of="Prep", bundle_pane="sample:prep")
        categories = category_models(
            [],
            order=("Samples & study",),
            samples=[member, sample("other"), sample("prep")],
        )
        html = Sidebar(categories, current="", open_sample="").html()

        children = re.findall(r'omnia-nav-child" data-pane="([^"]+)"', html)
        assert children == ["sample:other", "sample:prep", "sample:a_member"]
        assert 'data-inside="sample:prep"' in _child(html, "sample:a_member")
        assert "data-inside" not in _child(html, "sample:prep")

    def test_a_sample_being_prepared_opened_by_search_is_nested_too(self):
        html = _samples_sidebar(current="sample:draft")

        assert not _child(html, "sample:draft").endswith(" hidden>")

    def test_the_last_sample_opened_stays_nested_on_another_pane(self):
        html = _samples_sidebar(current="auto_flip", open_sample="sample:vocab")

        child = _child(html, "sample:vocab")
        assert not child.endswith(" hidden>") and "aria-current" not in child

    def test_the_open_pane_wins_over_the_last_sample(self):
        html = _samples_sidebar(current="sample:quiz", open_sample="sample:vocab")

        assert _child(html, "sample:vocab").endswith(" hidden>")
        assert not _child(html, "sample:quiz").endswith(" hidden>")

    def test_the_samples_pane_marks_its_item(self):
        html = _samples_sidebar(current="samples:library")

        assert 'aria-current="page"' in _child(html, "samples:library")

    def test_samples_matches_a_search_for_any_sample(self):
        assert 'data-family="sample:"' in _child(_samples_sidebar(), "samples:library")

    def test_features_is_a_labelled_button_at_the_right_of_the_heading(self):
        html = _samples_sidebar()
        head = html[
            html.rindex(
                '<div class="omnia-side-head">', 0, html.index(">Samples &amp;")
            ) :
        ]
        head = head[: head.index("</div></") + 6]

        assert head.index(">Samples &amp; study<") < head.index("samples:features")
        assert 'class="omnia-side-features"' in head
        assert 'aria-label="Note type features"' in head
        assert '<span class="omnia-side-features-name">Features</span>' in head
        assert "omnia-side-settings" not in head  # not the settings gear

    def test_the_features_pane_marks_its_button(self):
        html = _samples_sidebar(current="samples:features")

        assert 'aria-current="page"' in _child(html, "samples:features")
        assert html.count('aria-current="page"') == 1

    def test_no_features_button_without_a_sample_feature(self):
        assert "samples:features" not in _samples_sidebar(features=False)

    def test_it_reads_in_vietnamese(self):
        i18n.set_language("vi")
        html = _samples_sidebar()

        assert ">Mẫu<" in html and ">Tính năng<" in html
        assert 'aria-label="Tính năng của note type"' in html

    def test_a_category_of_samples_being_prepared_only_is_not_drawn(self):
        categories = category_models(
            [("Reviewing", [feature("auto_flip", name="Auto Flip")])],
            order=("Reviewing", "Samples & study"),
            samples=[sample("draft", hidden=True)],
            sample_features=[sample_feature()],
        )
        html = Sidebar(categories).html()

        assert "Samples &amp; study" not in html and "sample:draft" not in html
        assert "samples:" not in html


def _full_sidebar(current: str = "") -> str:
    """The sidebar as the window draws it: every category in its display order."""
    groups = [
        ("AI", [feature("smart_notes", name="Smart Notes", group="AI")]),
        ("Editing", [feature("note_maintenance", name="Note Maintenance")]),
    ]
    categories = category_models(groups, order=category_order())
    return Sidebar(categories, current=current).html()


class TestTheAiFeatures:
    """A Features button on the AI heading, as on the Samples one; Clippers is inside it."""

    def _head(self, html: str) -> str:
        head = html[
            html.rindex('<div class="omnia-side-head">', 0, html.index(">AI<")) :
        ]
        return head[: head.index('class="omnia-nav"')]

    def test_the_ai_heading_has_a_features_button(self):
        head = self._head(_full_sidebar())

        assert head.index(">AI<") < head.index('data-pane="ai:features"')
        assert 'class="omnia-side-features"' in head
        assert 'aria-label="AI features"' in head
        assert '<span class="omnia-side-features-name">Features</span>' in head

    def test_clippers_is_not_a_heading_nor_an_item_of_its_own(self):
        html = _full_sidebar()

        assert ">Clippers<" not in html and "settings:Clippers" not in html
        items = re.findall(r'class="omnia-nav"[^>]*data-pane="([^"]*)"', html)
        assert items == ["", "smart_notes", "note_maintenance"]

    def test_it_is_marked_while_its_pane_is_open(self):
        html = _full_sidebar(current="ai:features")

        assert re.search(r'data-pane="ai:features"[^>]*aria-current="page"', html)
        assert html.count('aria-current="page"') == 1

    def test_it_reads_in_vietnamese(self):
        i18n.set_language("vi")

        head = self._head(_full_sidebar())

        assert 'aria-label="Tính năng AI"' in head and ">Tính năng<" in head


class TestTheSidebar:
    def test_overview_comes_first_then_every_feature_grouped(self):
        html = _sidebar()
        order = re.findall(r'class="omnia-nav"[^>]*data-pane="([^"]*)"', html)

        assert order == [
            "",
            "auto_flip",
            "audio_speed",
            "answer_grading",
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
