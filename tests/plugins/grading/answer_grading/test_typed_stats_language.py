"""The Statistics-screen panel speaks Omnia's interface language, without leaking globals.

The panel is evaluated into pages Anki owns, so its translator must stay its own; and its
template is mounted after the page's static-text pass, so the mount gives it its language.
"""

from __future__ import annotations

import shutil
import subprocess
import types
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
        ):
            assert f'data-vi="{vi}"' in html
        assert 'data-vi-title="Bấm để chuyển giữa số thẻ và số lượt"' in html
