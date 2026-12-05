"""The Cultivation page's markup: a shell the script fills from the status card.

The page draws itself from JSON (``window.cultivation.update(domain, card)``) rather than being
re-rendered from Python, because the card arrives from a background read, and a whole-page reload
would throw away whatever tab and scroll position the user is on.

Pure string building, no ``aqt`` — so the page unit-tests headless.
"""

from __future__ import annotations

from omnia.gui.assets import read_asset, with_i18n, with_sender, with_tokens
from omnia.gui.settings.categories import feature_style


def build_cultivation_html(*, dark: bool) -> str:
    """Build the complete Cultivation page, on Omnia's tokens and in Cultivation's own hue."""
    return read_asset(__file__, "web", "cultivation.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style("cultivation", "Progress").hue,
        css=with_tokens(read_asset(__file__, "web", "cultivation.css")),
        js=with_i18n(with_sender(read_asset(__file__, "web", "cultivation.js"))),
    )
