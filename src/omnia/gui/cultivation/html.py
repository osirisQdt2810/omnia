"""The Cultivation page's markup: a shell the script fills from the status card.

The page draws itself from JSON (``window.cultivation.update(domain, card)``) rather than being
re-rendered from Python, because the card arrives from a background read, and a whole-page reload
would throw away whatever tab and scroll position the user is on.

Pure string building, no ``aqt`` — so the page unit-tests headless.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from omnia.gui.shell.kit.assets import (
    info_marker,
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.settings.categories import feature_style


def build_cultivation_html(*, dark: bool, settings: Mapping[str, Any]) -> str:
    """Build the complete Cultivation page, on Omnia's tokens and in Cultivation's own hue.

    ``settings`` is what its *How it counts* tab sets (``CultivationPage.settings_payload``),
    baked in as ``window.__CV``. The ⓘ a setting's name carries (``gui/shell/kit/web/info-marker.*``)
    comes before the page's own sheet and script.
    """
    info_css, info_js = info_marker()
    return read_asset(__file__, "web", "cultivation.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style("cultivation", "Progress").hue,
        css=with_tokens(
            info_css + "\n" + read_asset(__file__, "web", "cultivation.css")
        ),
        payload=script_safe(json.dumps(settings)),
        js=with_i18n(
            with_sender(info_js + "\n" + read_asset(__file__, "web", "cultivation.js"))
        ),
    )
