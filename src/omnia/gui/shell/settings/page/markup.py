"""The small pieces every part of the settings page draws: icons, switches and the (i) popover.

Everything a string here takes from a plugin is escaped before it becomes markup; the only raw
values are this package's own SVG path constants, and those are escaped too, so the safety does
not depend on who edits a table.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import html
import re
from itertools import groupby

from omnia.core.language.i18n import ShortcutLabel, t

#: The page's own glyphs (24x24, stroked), beside the features' and panes' icons.
ICONS = {
    "logo": (
        "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z "
        "M12 3v5 M21 12h-5"
    ),
    "search": "M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z M21 21l-4.3-4.3",
    "home": "M3 10.5 12 4l9 6.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
    "chevron": "M9 6l6 6-6 6",
    "guide": ("M4 19.5V5a2 2 0 0 1 2-2h13v15H6a2 2 0 0 0-2 2 2 2 0 0 0 2 2h13 M8 7h7"),
    # Stacked layers: one feature's settings, a layer per note type (ADR-090).
    "note_types": "M12 3 2 8l10 5 10-5z M2 13l10 5 10-5 M2 17.5l10 5 10-5",
    "alert": (
        "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z "
        "M12 9v4 M12 17h.01"
    ),
    # A category's settings: the one glyph every reader takes for "settings".
    "gear": (
        "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z "
        "M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 "
        "0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 "
        "1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 "
        "1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l"
        "-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3"
        "a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 "
        "2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h"
        "-.09a1.65 1.65 0 0 0-1.51 1z"
    ),
}

#: A popover heading: a line that is bold and nothing else, e.g. ``**What it is**``.
_TIP_HEADING = re.compile(r"^\*\*([^*]+)\*\*$")
#: Inline bold inside a bullet or a paragraph. Applied AFTER escaping, which leaves ``*`` alone.
_TIP_BOLD = re.compile(r"\*\*([^*]+?)\*\*")
_TIP_BULLET = "- "


def icon_svg(path: str) -> str:
    """An icon from SVG path data, hidden from assistive tech: its name is always beside it.

    No ``title=``: the page bans raw browser tooltips (unstyled, slow and untouchable).
    """
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
        f'focusable="false"><path d="{html.escape(path)}"/></svg>'
    )


def switch_html(plugin_id: str, *, on: bool, label: str, large: bool = False) -> str:
    """A feature's on/off switch, named for assistive tech by ``label``.

    Every switch of one feature carries its id (``data-id``), so the page keeps the overview's
    row, the pane's master switch and the sidebar's dot saying the same thing.
    """
    size = " omnia-switch-lg" if large else ""
    checked = " checked" if on else ""
    return (
        f'<label class="omnia-switch{size}">'
        f'<input type="checkbox" role="switch" data-id="{html.escape(plugin_id)}" '
        f'aria-label="{html.escape(label)}"{checked}>'
        '<span class="omnia-slider"></span>'
        "</label>"
    )


def render_tip(text: str) -> str:
    """Render a plugin's ``tooltip`` — a tiny, safe markdown subset — as popover HTML.

    ``FeaturePlugin.tooltip`` stays a plain string (anything that reads it as text still
    can), and the popover gives it structure with exactly three line kinds:

    * ``**Heading**`` — a line that is bold and nothing else → a section heading;
    * ``- item`` — consecutive bullet lines → one list;
    * anything else → a paragraph, consecutive lines joined by ``<br>``.

    A blank line only separates. ``**bold**`` inside a bullet or a paragraph is the one inline
    mark. EVERYTHING is escaped before any of it is turned into markup, so a ``<`` in a
    tooltip is a ``<`` on screen and never a tag: the subset adds tags, it never lets one in.

    The grammar is deliberately this small. A popover is read in a few seconds; headings and
    bullets are what make it scannable, and every further feature (links, nesting, code) is a
    way for one plugin's help to stop looking like the others'.
    """
    blocks: list[str] = []
    lines = (line.strip() for line in text.strip().splitlines())
    for kind, run in groupby(lines, key=_tip_line_kind):
        items = list(run)
        if kind == "heading":
            blocks.extend(
                f'<div class="omnia-tip-h">{html.escape(_heading_text(line))}</div>'
                for line in items
            )
        elif kind == "bullet":
            entries = "".join(
                f"<li>{_tip_inline(line[len(_TIP_BULLET) :])}</li>" for line in items
            )
            blocks.append(f'<ul class="omnia-tip-list">{entries}</ul>')
        elif kind == "text":
            body = "<br>".join(_tip_inline(line) for line in items)
            blocks.append(f'<div class="omnia-tip-p">{body}</div>')
    return "".join(blocks)


def _tip_line_kind(line: str) -> str:
    """Classify one stripped tooltip line: heading, bullet, blank or text."""
    if not line:
        return "blank"
    if _TIP_HEADING.match(line):
        return "heading"
    if line.startswith(_TIP_BULLET):
        return "bullet"
    return "text"


def _heading_text(line: str) -> str:
    """The words inside a ``**Heading**`` line (the caller already classified it)."""
    match = _TIP_HEADING.match(line)
    return match.group(1).strip() if match else line


def _tip_inline(text: str) -> str:
    """Escape ``text``, then turn its ``**bold**`` spans into ``<b>``."""
    return _TIP_BOLD.sub(r"<b>\1</b>", html.escape(text))


def tip_html(tooltip: str, description: str, *, usage: str = "") -> str:
    """The (i) popover beside a feature's name, or "" when there is no extended help.

    It holds the plugin's tooltip (what it is, what it does, an example, tips) and ends with its
    one-line ``usage`` under a **How to use** heading. The full guide is the pane's own Guide
    button, so the popover carries no link of its own.

    Only shown when the plugin's ``tooltip`` adds something beyond its ``description``, which is
    already on screen. The body is :func:`render_tip`'s headed sections and bullets, inside a
    body element of its own: when a window is too short for the whole popover, the page caps
    THAT element's height and it scrolls, while the popover box keeps its arrow (an
    ``overflow`` on the box would clip it).
    """
    extra = tooltip.strip()
    if extra == description.strip():
        extra = ""
    # The help names shortcuts as they are bound (Ctrl+J); a Mac reads them as ⌘J.
    keys = ShortcutLabel()
    extra, usage = keys.in_text(extra), keys.in_text(usage)
    how = ""
    if usage.strip():
        how = (
            '<div class="omnia-tip-how">'
            f'<div class="omnia-tip-h">{html.escape(t("How to use", "Cách dùng"))}</div>'
            f'<div class="omnia-tip-p">{html.escape(usage.strip())}</div>'
            "</div>"
        )
    if not extra and not how:
        return ""
    more = html.escape(t("More about this feature", "Thêm về tính năng này"))
    return (
        f'<div class="omnia-info" tabindex="0" aria-label="{more}">'
        '<span class="omnia-info-icon">i</span>'
        '<div class="omnia-tip" role="tooltip">'
        f'<div class="omnia-tip-body">{render_tip(extra) if extra else ""}{how}</div>'
        "</div>"
        "</div>"
    )
