"""The Statistics-screen panel speaks Omnia's interface language, without leaking globals.

The panel is evaluated into pages Anki owns, so its translator must stay its own; and its
template is mounted after the page's static-text pass, so the mount gives it its language.
"""

from __future__ import annotations

import types
from pathlib import Path

import omnia.gui.typed_accuracy as _ta_gui
from omnia.core import i18n
from omnia.gui.typed_accuracy.stats_injector import StatsInjector

_WEB_DIR = Path(_ta_gui.__file__).resolve().parent / "web"


def _panel_js() -> str:
    evals: list[str] = []
    StatsInjector(_WEB_DIR).inject(types.SimpleNamespace(eval=evals.append))
    return evals[-1]


class TestThePanelScript:
    def test_it_carries_the_language_it_was_built_in(self):
        i18n.set_language("vi")
        assert 'window.__OMNIA_LANG = "vi";' in _panel_js()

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
        html = (_WEB_DIR / "typed_accuracy.html").read_text(encoding="utf-8")
        for vi in ("Độ chính xác khi gõ", "Gồm cả deck con", "Sai", "Thiếu", "Tổng"):
            assert f'data-vi="{vi}"' in html
        assert 'data-vi-title="Bấm để chuyển giữa số thẻ và số lượt"' in html
