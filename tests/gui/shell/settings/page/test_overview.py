"""Tests for the overview: every feature as a row, with its status line and switch."""

from __future__ import annotations

import re

from omnia.core.language import i18n
from omnia.gui.shell.settings.page import Overview, category_models
from tests.gui.shell.settings.page.fixtures import feature, sample, section_tab


def _row(html: str, plugin_id: str) -> str:
    """The markup of ``plugin_id``'s row only (rows do not nest)."""
    start = html.index(f'data-id="{plugin_id}"')
    start = html.rindex("<div", 0, start)
    end = html.index('<span class="omnia-chev"', start)
    return html[start:end]


def _overview(*features, tabs=None) -> str:
    groups = [("Reviewing", list(features))] if features else []
    return Overview(category_models(groups, settings_tabs=tabs)).html()


class TestTheOverview:
    def test_it_counts_the_features_that_are_on(self):
        html = _overview(feature("a", enabled=True), feature("b"), feature("c"))

        assert '<span class="omnia-ov-on">1</span>' in html
        assert '<span class="omnia-ov-total"> / 3</span>' in html

    def test_one_row_per_feature_under_its_category(self):
        html = _overview(feature("a", name="Auto Flip"), feature("b", name="Speed"))

        assert html.count('<div class="omnia-frow') == 2
        assert ">Reviewing</h2>" in html
        assert html.index(">Auto Flip<") < html.index(">Speed<")

    def test_a_row_that_is_on_shows_its_status_line(self):
        html = _overview(
            feature("a", enabled=True, active=True, status_line="Question 3 s")
        )
        row = _row(html, "a")

        assert 'class="omnia-frow" data-id="a"' in row
        assert (
            '<span class="omnia-frow-line omnia-frow-status">Question 3 s</span>' in row
        )

    def test_a_row_without_a_status_line_shows_its_description(self):
        row = _row(_overview(feature("a", enabled=True, active=True)), "a")

        assert '<span class="omnia-frow-line omnia-frow-status">Desc</span>' in row

    def test_a_row_that_is_off_is_marked_so_its_description_shows(self):
        row = _row(_overview(feature("a", status_line="Question 3 s")), "a")

        assert 'class="omnia-frow omnia-off" data-id="a"' in row
        assert '<span class="omnia-frow-line omnia-frow-desc">Desc</span>' in row

    def test_a_failed_enable_says_so_in_words(self):
        row = _row(_overview(feature("a", enabled=True, active=False)), "a")

        assert 'class="omnia-frow omnia-failed"' in row
        assert "failed to enable — see logs" in row

    def test_each_row_has_its_switch_the_way_in_and_a_job_strip(self):
        row = _row(_overview(feature("a", enabled=True, active=True)), "a")

        assert 'data-id="a" aria-label="Name" checked>' in row
        assert '<button type="button" class="omnia-frow-open" data-pane="a">' in row
        assert 'data-progress="none"' in row
        assert (
            '<button type="button" class="omnia-job-stop" data-stop="a">Stop</button>'
            in row
        )

    def test_no_button_sits_inside_another(self):
        html = _overview(feature("a"), feature("b", enabled=True))

        for button in re.findall(r"<button.*?</button>", html, re.S):
            assert "<button" not in button[len("<button") :]

    def test_a_categorys_settings_open_from_its_heading_not_a_row(self):
        html = _overview(feature("a"), tabs={"Reviewing": [section_tab("x")]})
        head = html[
            html.index("omnia-ov-section-head") : html.index('class="omnia-group"')
        ]

        assert (
            '<button type="button" class="omnia-ov-settings omnia-settings-link" '
            'data-pane="settings:Reviewing">'
        ) in head
        assert "Reviewing settings</button>" in head
        assert html.count('<div class="omnia-frow') == 1

    def test_a_category_without_settings_has_no_button(self):
        assert "omnia-ov-settings" not in _overview(feature("a"))

    def test_omnias_own_windows_are_not_rows(self):
        # Sync belongs to the whole add-on: a button on Omnia's row, not a category's list.
        assert 'data-action="sync"' not in _overview(feature("a"))

    def test_a_sample_is_a_row_with_its_status_and_no_switch(self):
        categories = category_models(
            [("Reviewing", [feature("a")])],
            order=("Reviewing", "Samples & study"),
            samples=[
                sample(
                    "vocab", title="AnkiVocabulary", status="Installed", tone="green"
                )
            ],
        )
        html = Overview(categories).html()
        row = html[html.index('data-sample="vocab"') :].split(
            '<span class="omnia-chev"'
        )[0]

        assert 'data-pane="sample:vocab"' in row and ">AnkiVocabulary<" in row
        assert 'class="omnia-tone-dot" data-hue="green"' in row and ">Installed<" in row
        assert 'role="switch"' not in row
        # A sample is not a feature: it is not counted among them.
        assert '<span class="omnia-ov-total"> / 1</span>' in html

    def test_a_sample_being_prepared_is_not_a_row(self):
        categories = category_models(
            [("Reviewing", [feature("a")])],
            order=("Reviewing", "Samples & study"),
            samples=[sample("vocab"), sample("draft", hidden=True)],
        )
        html = Overview(categories).html()

        assert 'data-sample="vocab"' in html and 'data-sample="draft"' not in html

    def test_a_category_of_samples_being_prepared_only_is_not_a_section(self):
        categories = category_models(
            [("Reviewing", [feature("a")])],
            order=("Reviewing", "Samples & study"),
            samples=[sample("draft", hidden=True)],
        )

        assert "Samples &amp; study" not in Overview(categories).html()

    def test_with_no_feature_it_says_so(self):
        html = _overview()

        assert "No feature plugins are installed." in html
        assert '<span class="omnia-ov-total"> / 0</span>' in html

    def test_it_reads_vietnamese_in_vietnamese(self):
        i18n.set_language("vi")
        html = _overview(feature("a", enabled=True))

        assert "tính năng đang bật" in html
        assert "Ôn tập" in html

    def test_hidden_when_a_pane_opens_first(self):
        overview = Overview(category_models([("Reviewing", [feature("a")])]))

        assert 'aria-labelledby="omnia-ov-title" hidden>' in overview.html(hidden=True)
        assert 'aria-labelledby="omnia-ov-title">' in overview.html()

    def test_text_is_escaped(self):
        html = _overview(
            feature("a", name="<b>x</b>", description="a & b", status_line="<u>s</u>")
        )

        assert "<b>x</b>" not in html and "<u>s</u>" not in html
        assert "a &amp; b" in html


class TestTheClippers:
    """A page with no switch: one row in the AI section, opening the AI Features pane."""

    def _html(self) -> str:
        from omnia.gui.shell.settings.categories import category_order

        groups = [("AI", [feature("smart_notes", name="Smart Notes", group="AI")])]
        return Overview(category_models(groups, order=category_order())).html()

    def test_it_is_a_row_of_the_ai_section_that_opens_its_pane(self):
        html = self._html()
        section = html[html.index('aria-label="AI"') :]
        section = section[: section.index("</section>")]

        assert section.count('<div class="omnia-frow') == 2
        row = section[section.index('data-pane="ai:features"') :]
        row = row[: row.index("</div>")]
        assert "Clippers" in row and "Install the clippers" in row
        assert "omnia-switch" not in row
        assert 'aria-label="Clippers"' not in html  # no section of its own

    def test_it_is_not_counted_as_a_feature(self):
        assert '<span class="omnia-ov-total"> / 1</span>' in self._html()
