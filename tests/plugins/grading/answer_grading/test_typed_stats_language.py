"""The Statistics-screen panel speaks Omnia's interface language, without leaking globals.

The panel is evaluated into pages Anki owns, so its translator must stay its own; and its
template is mounted after the page's static-text pass, so the mount gives it its language.
"""

from __future__ import annotations

import shutil
import subprocess
import types
from html.parser import HTMLParser
from pathlib import Path

import pytest

import omnia.gui.grading.answer_grading as _ta_gui
from omnia.core.language import i18n
from omnia.gui.grading.answer_grading.stats_injector import StatsInjector

_WEB_DIR = Path(_ta_gui.__file__).resolve().parent / "web"


def _panel_js() -> str:
    evals: list[str] = []
    StatsInjector(_WEB_DIR).inject(types.SimpleNamespace(eval=evals.append))
    return evals[-1]


class TestThePanelScript:
    def test_it_carries_the_language_it_was_built_in(self):
        i18n.set_language("vi")
        assert 'const __OMNIA_LANG = "vi";' in _panel_js()

    def test_it_leaves_ankis_page_alone(self):
        # Evaluated into Anki's own webviews: no language set on their window, and no static
        # text pass over their document — only over the card the panel mounts.
        js = _panel_js()
        assert "window.__OMNIA_LANG" not in js
        assert "applyStaticText(document.body);" not in js

    @pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
    def test_its_translator_reads_the_panels_own_language(self):
        i18n.set_language("vi")
        from omnia.gui.shell.kit.assets import with_i18n

        script = (
            "globalThis.window = {};\n(function () {\n"
            + with_i18n('console.log(JSON.stringify(t("Total", "Tổng")));', page=False)
            + "\n})();\nconsole.log(JSON.stringify(window.__OMNIA_LANG === undefined));"
        )
        result = subprocess.run(
            ["node", "-e", script], capture_output=True, encoding="utf-8", timeout=60
        )

        assert result.returncode == 0, result.stderr
        assert result.stdout.split() == ['"Tổng"', "true"]

    def test_its_translator_is_scoped_to_the_panel(self):
        js = _panel_js()
        # One function around everything, so `function t` is the panel's, not the page's.
        assert js.startswith("(function () {\n")
        assert js.rstrip().endswith("})();")
        assert js.index("function t(") > 0

    def test_the_mounted_template_gets_its_language(self):
        donut = (_WEB_DIR / "03-donut.js").read_text(encoding="utf-8")
        mount = donut.index("card = makeCardElement();")
        assert "applyStaticText(card);" in donut[mount:]


class TestTheTemplate:
    def test_every_label_carries_its_vietnamese(self):
        html = (_WEB_DIR / "stats.html").read_text(encoding="utf-8")
        for vi in (
            "Gõ",
            "Chọn",
            "Gồm cả deck con",
            "Sai",
            "Thiếu",
            "Tổng",
            "chọn đúng",
            "Đúng",
            "Trung vị mỗi câu",
            "Theo note type",
            "Tất cả",
            "Tùy chọn…",
        ):
            assert f'data-vi="{vi}"' in html
        assert 'data-vi-title="Bấm để chuyển giữa số thẻ và số lượt"' in html


class _RangeOptions(HTMLParser):
    """The ``<option>``s of ``select#ta_range``: ``(value, selected, data-vi)`` in order."""

    def __init__(self) -> None:
        super().__init__()
        self.options: list[tuple[str, bool, str]] = []
        self.selects = 0
        self._inside = False

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "select" and attr.get("id") == "ta_range":
            self.selects += 1
            self._inside = True
        elif tag == "option" and self._inside:
            self.options.append(
                (attr["value"], "selected" in attr, attr.get("data-vi") or "")
            )

    def handle_endtag(self, tag):
        if tag == "select":
            self._inside = False


def _web(name: str) -> str:
    return (_WEB_DIR / name).read_text(encoding="utf-8")


class TestTheRangePicker:
    """One dropdown holds the ranges the radio buttons used to (same keys, same requests)."""

    def test_one_dropdown_holds_every_range_in_order(self):
        parser = _RangeOptions()
        parser.feed(_web("stats.html"))

        assert parser.selects == 1
        assert [value for value, _, _ in parser.options] == [
            "current",
            "backlog",
            "1m",
            "1w",
            "3d",
            "1d",
            "custom",
        ]
        assert [value for value, selected, _ in parser.options if selected] == [
            "current"
        ]
        assert all(vi for _, _, vi in parser.options)

    def test_no_radio_buttons_are_left(self):
        assert 'name="ta_range"' not in _web("stats.html")
        assert "input[name='ta_range']" not in _web("04-table.js")

    def test_the_panel_reads_and_watches_the_dropdown(self):
        js = _web("04-table.js")
        assert 'document.getElementById("ta_range")' in js
        assert 'range.addEventListener("change"' in js

    def test_every_key_still_maps_to_a_window(self):
        js = _web("04-table.js")
        for key in ("backlog", "1m", "1w", "3d", "1d", "custom"):
            assert f'rangeKey === "{key}"' in js
        # "current" is the fallthrough: the session's opening, asked of Python.
        assert 'pycmdAsync("get_session_open_ms"' in js

    def test_custom_still_shows_its_inputs(self):
        html = _web("stats.html")
        assert 'id="ta_custom_row"' in html
        assert 'id="ta_from"' in html and 'id="ta_to"' in html
        assert 'showCustomRow(rangeKey === "custom")' in _web("04-table.js")


class TestTheCardFrame:
    """The panel is drawn as one of Anki's own Statistics cards."""

    def test_the_title_is_a_page_heading(self):
        assert '<h1 class="ta-title"' in _web("stats.html")

    def test_the_mount_takes_the_classes_of_ankis_card(self):
        js = _web("03-donut.js")
        adopt = js[js.index("function adoptCardClass") :]
        assert 'findTextNodeExact("Today")' in adopt
        assert "ankiCard.className" in adopt
        assert "heading.className" in adopt
        # Re-read on every refresh, so a theme switch on Anki's side reaches the card.
        assert "adoptCardClass(card);" in _web("04-table.js")

    def test_the_css_draws_the_same_frame_without_those_classes(self):
        css = _web("stats.css")
        frame = css[css.index(".ta-card {") :]
        frame = frame[: frame.index("}")]
        assert "var(--canvas-elevated" in frame
        assert "var(--border-subtle" in frame
        assert "box-shadow" in frame
        assert ".night-mode .ta-card {" in css
        title = css[css.index("h1.ta-title {") :]
        assert "border-bottom: 1px solid var(--border" in title[: title.index("}")]


class TestTheChoiceTab:
    """Choice is a chart that never outgrows the card, not a table by note type."""

    def test_no_table_is_left(self):
        assert "<table" not in _web("stats.html")
        assert "<table" not in _web("05-choice.js")

    def test_the_share_right_is_a_donut_drawn_like_typings(self):
        assert 'id="ta_ch_donut"' in _web("stats.html")
        assert "renderDonut(donut, answers ? [" in _web("05-choice.js")

    def test_note_types_are_bars_capped_with_more(self):
        js = _web("05-choice.js")
        assert "const CHOICE_BARS = 5;" in js
        assert "rows.slice(0, CHOICE_BARS)" in js
        assert 't("+{n} more", "+{n} nữa"' in js
        assert ".ta-bars-scroll {" in _web("stats.css")

    def test_the_split_and_the_empty_line_stay(self):
        html = _web("stats.html")
        assert 'id="ta_ch_clicks"' in html and 'id="ta_ch_quizzes"' in html
        assert 'id="ta_ch_empty"' in html
