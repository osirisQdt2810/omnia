"""Tests for the overview: every feature as a row, with its status line and switch."""

from __future__ import annotations

import re

from omnia.core import i18n
from omnia.gui.settings.page import Overview, category_models
from tests.gui.settings.page.fixtures import feature


def _row(html: str, plugin_id: str) -> str:
    """The markup of ``plugin_id``'s row only (rows do not nest)."""
    start = html.index(f'data-id="{plugin_id}"')
    start = html.rindex("<div", 0, start)
    end = html.index('<span class="omnia-chev"', start)
    return html[start:end]


def _overview(*features, settings=()) -> str:
    groups = [("Reviewing", list(features))] if features else []
    return Overview(category_models(groups, settings_categories=settings)).html()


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

    def test_a_categorys_window_is_a_row_without_a_switch(self):
        html = _overview(feature("a"), settings=("Reviewing",))
        start = html.index('data-action="category-settings"')
        window = html[html.rindex("<div", 0, start) : html.index("</div>", start)]

        assert 'data-for="Reviewing"' in window
        assert "omnia-switch" not in window

    def test_omnias_own_windows_are_not_rows(self):
        # Sync belongs to the whole add-on: the sidebar's last group, not a category's list.
        assert 'data-action="sync"' not in _overview(feature("a"))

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
