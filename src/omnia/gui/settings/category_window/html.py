"""Pure HTML builder for a category's settings window (ADR-041).

A header, one tab per settings section, each saved as it changes, and a footer with Close and the
reason a change was refused. Each tab wears its section's icon and hue, and opens with the
section's live preview (``gui/settings/previews``). Its fields are drawn by the settings page's
own form script (``FORM_JS_PARTS`` of ``gui/settings/web``) on the settings page's own sheet,
from the baked tab payloads — so a section reads exactly as its pane does.
Everything is inlined, because the host webview applies a strict CSP.

Imports nothing from ``aqt``/``anki``, so it tests headless.
"""

from __future__ import annotations

import html
import json
from collections.abc import Sequence
from typing import Any

from omnia.core import i18n
from omnia.core.i18n import t
from omnia.gui.assets import (
    read_asset,
    read_assets,
    script_safe,
    with_i18n,
    with_tokens,
)
from omnia.gui.settings import html as settings_html
from omnia.gui.settings.page.markup import icon_svg
from omnia.gui.settings.previews import Previews

#: The window's own script, around the settings form (see each file's header).
_WINDOW_JS_HEAD = "01-window.js"
_WINDOW_JS_TAIL = "09-window.js"


def build_category_settings_html(
    *,
    category: str,
    tabs: Sequence[dict[str, Any]],
    dark: bool,
) -> str:
    """Build the window's page, in Omnia's current language.

    Args:
        category: The category's name as shown (already in the current language).
        tabs: One payload per section, in tab order (``CategorySettings.tab_payload``): its id,
            name, description, icon and hue, whether its guide ships, and its fields.
        dark: Render the dark palette (Anki night mode) when True, else the light palette.

    Returns:
        A complete, self-contained HTML document string.
    """
    settings_css = read_asset(settings_html.__file__, "web", "settings.css")
    form_js = read_assets(
        settings_html.__file__, "web", names=settings_html.FORM_JS_PARTS
    )
    script = "\n".join(
        [
            f"window.__OMNIA_TABS = {script_safe(json.dumps(list(tabs)))};",
            read_asset(__file__, "web", _WINDOW_JS_HEAD),
            form_js,
            Previews.js(),
            read_asset(__file__, "web", _WINDOW_JS_TAIL),
        ]
    )
    # ``web/window.html`` is consumed by str.format, so it never holds a literal brace of its
    # own; the CSS, the script and the markup below arrive as VALUES.
    return read_asset(__file__, "web", "window.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        lang=i18n.language(),
        title=html.escape(window_heading(category)),
        css=with_tokens(
            "\n".join(
                [
                    settings_css,
                    Previews.css(),
                    read_asset(__file__, "web", "window.css"),
                ]
            )
        ),
        tabs="\n".join(
            _tab_html(tab, first=index == 0) for index, tab in enumerate(tabs)
        ),
        panels="\n".join(
            _panel_html(tab, first=index == 0) for index, tab in enumerate(tabs)
        ),
        js=with_i18n(script),
    )


def window_heading(category: str) -> str:
    """The window's heading, and the second half of its title: "Grading settings"."""
    return t("{category} settings", "Cài đặt: {category}", category=category)


def _icon(tab: dict[str, Any], cls: str) -> str:
    """The section's icon tile, in its hue: the one place a section wears colour."""
    return f'<span class="{cls}" aria-hidden="true">{icon_svg(str(tab.get("icon", "")))}</span>'


def _tab_html(tab: dict[str, Any], *, first: bool) -> str:
    tab_id = html.escape(str(tab["id"]))
    return (
        f'<button type="button" class="omnia-tab" role="tab" id="omnia-tab-{tab_id}" '
        f'data-tab="{tab_id}" data-hue="{html.escape(str(tab.get("hue", "")))}" '
        f'aria-controls="omnia-panel-{tab_id}" '
        f'aria-selected="{str(first).lower()}" tabindex="{0 if first else -1}">'
        f"{_icon(tab, 'omnia-tab-ico')}{html.escape(str(tab['name']))}</button>"
    )


def _panel_html(tab: dict[str, Any], *, first: bool) -> str:
    tab_id = html.escape(str(tab["id"]))
    guide = (
        f'<button type="button" class="omnia-guide" data-id="{tab_id}">'
        f"{html.escape(t('Details →', 'Chi tiết →'))}</button>"
        if tab.get("guide")
        else ""
    )
    return (
        f'<section class="omnia-tab-panel" role="tabpanel" id="omnia-panel-{tab_id}" '
        f'aria-labelledby="omnia-tab-{tab_id}" data-tab="{tab_id}" '
        f'data-hue="{html.escape(str(tab.get("hue", "")))}"'
        f'{"" if first else " hidden"}>'
        '<div class="omnia-tab-intro">'
        f"{_icon(tab, 'omnia-tab-intro-ico')}"
        f'<p class="omnia-tab-desc">{html.escape(str(tab.get("description", "")))}</p>'
        f"{guide}</div>"
        f'<div class="omnia-config-fields" data-fields="{tab_id}"></div>'
        "</section>"
    )
