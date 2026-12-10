"""Inject the interactive answer-grading panel into Anki's Statistics screen.

Reads the bundled web assets (CSS + HTML template + the ordered JS pieces) and ``eval``s them
into the stats webview, mirroring the reference's ``stats_injector``: the CSS is installed
into a ``<style>`` element, the HTML template is stashed on ``window.__TA_HTML_TEMPLATE`` for
the JS to mount, then the JS runs (and gates itself to the stats DOM). The assets live in a
``web/`` folder next to the feature's GUI module, so no Anki import is needed to read them —
only ``webview.eval`` is Anki glue, and that webview is passed in.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.gui.shell.kit.assets import with_i18n

logger = get_logger("answer_grading")

_CSS_STYLE_ID = "answer-grading-stats-css"

# The panel script is split into cohesive pieces; they are read in this exact order and joined
# with ``"\n"`` into one function (the first opens it, the last closes it).
_JS_PARTS = (
    "01-bridge.js",
    "02-format.js",
    "03-donut.js",
    "04-table.js",
    "05-choice.js",
    "06-boot.js",
)


def _scoped(js: str) -> str:
    """``js`` inside a function of its own.

    The panel is evaluated into pages Anki owns (the Statistics screen, and every other styled
    webview, where it stands down): its translator ``t()``, ``applyStaticText()`` and its
    language (``with_i18n(..., page=False)``) must stay the panel's, not become globals of those
    pages.
    """
    return "(function () {\n" + js + "\n})();"


class StatsInjector:
    """Loads the panel assets and evaluates them into a stats webview."""

    def __init__(self, web_dir: Path) -> None:
        """Initialise the injector.

        Args:
            web_dir: Directory holding ``answer_grading.{css,html}`` plus the ordered
                ``0N-*.js`` script pieces.
        """
        self._web_dir = web_dir

    def _read(self, name: str) -> str:
        return (self._web_dir / name).read_text(encoding="utf-8")

    def _read_js(self) -> str:
        return "\n".join(self._read(name) for name in _JS_PARTS)

    def inject(self, webview: Any) -> None:
        """Install the CSS, stash the HTML template, and run the panel JS in ``webview``.

        Resilient: a missing asset or eval error is logged, never raised — this fires on the
        stats screen and must not break it.
        """
        try:
            css = self._read("stats.css")
            html = self._read("stats.html")
            js = _scoped(with_i18n(self._read_js(), page=False))
        except OSError:
            logger.exception("answer_grading: failed to read panel assets")
            return

        try:
            webview.eval(f"""
(function(){{
  try {{
    var id = {json.dumps(_CSS_STYLE_ID)};
    var el = document.getElementById(id);
    if (!el) {{
      el = document.createElement("style");
      el.id = id;
      document.head.appendChild(el);
    }}
    el.textContent = {json.dumps(css)};
  }} catch(e) {{}}
}})();
""")
            webview.eval(f"""
(function(){{
  try {{
    window.__TA_HTML_TEMPLATE = {json.dumps(html)};
  }} catch(e) {{}}
}})();
""")
            webview.eval(js)
        except Exception:
            logger.exception("answer_grading: panel injection failed")
