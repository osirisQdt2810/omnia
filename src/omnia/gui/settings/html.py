"""Pure HTML/CSS/JS builder for the Omnia settings page.

The settings dialog (``dialog.py``) is thin Qt/webview glue; all of the page's
markup lives in asset files under the sibling ``web/`` folder (``web/settings.html``,
``web/settings.css`` and the ``web/0N-*.js`` pieces of its script) and is assembled here by a
pure, unit-testable function. Everything is inlined into one document (no external
<link>/<script src>) because the host webview applies a strict CSP.

The page has TWO views inside that one document: a landing grid of category tiles, and one
detail view per category holding that category's feature cards. Every view is rendered up
front and all but one is ``hidden``; switching between them is client-side JS, so opening a
category costs no round trip and needs no extra ``pycmd`` op. The page still talks back to
Python through the shared :class:`~omnia.gui.web_dialog.WebDialog` bridge with the same two:

* ``toggle`` ``{"id": <plugin_id>, "enabled": <bool>}`` → returns the new active state, so JS
  can reflect a failed enable.
* ``configure`` ``{"id": <plugin_id>}`` → opens the plugin's config dialog on the Qt side.

Everything on the page is in Omnia's current language (``core/i18n``): plugin text and the
tables below are ``Text`` pairs resolved here with ``tr()``, the page's own words are ``t()``
pairs, and the header carries the EN | VI switch (``set-language``), which re-renders the page.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

import html
import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from itertools import groupby

from omnia.core import i18n
from omnia.core.i18n import Text, t, tr
from omnia.core.labels import AI_SETTINGS_WINDOW
from omnia.gui.assets import read_asset, read_assets, with_i18n, with_tokens
from omnia.gui.settings.categories import CategoryStyle, category_style

_NON_SLUG = re.compile(r"[^a-z0-9]+")
#: A popover heading: a line that is bold and nothing else, e.g. ``**What it is**``.
_TIP_HEADING = re.compile(r"^\*\*([^*]+)\*\*$")
#: Inline bold inside a bullet or a paragraph. Applied AFTER escaping, which leaves ``*`` alone.
_TIP_BOLD = re.compile(r"\*\*([^*]+?)\*\*")
_TIP_BULLET = "- "
#: A category tile's count. Written once, here; settings.js rewrites only the number in <b>.
_TILE_COUNT = Text("{on} of {total} on", "{on}/{total} đang bật")

#: The settings FORM's script: the controls and the rows they sit in, drawn from a feature's
#: declared fields. Shared by every page that shows such settings, inside that page's IIFE.
FORM_JS_PARTS = ["03-controls.js", "04-bands.js", "04-map.js", "05-form.js"]

#: The page script's pieces, in load order: one IIFE, opened by the first and closed by the
#: last (see each file's header).
_PAGE_JS_PARTS = ["01-page.js", "02-tips.js", *FORM_JS_PARTS, "06-panel.js"]


@dataclass(frozen=True)
class PluginCardModel:
    """View-model for one feature card (already resolved from a plugin + manager state).

    ``description``, ``tooltip`` and ``usage`` are the plugin's own values — ``Text`` pairs —
    and are resolved at render time, so one model renders in either language.
    """

    id: str
    name: str
    description: str
    tooltip: str
    enabled: bool
    active: bool
    configurable: bool
    #: The plugin's one-line "How to use" (plain text); no line when empty.
    usage: str = ""
    #: Whether the plugin's guide ships, so the card offers a Details button.
    has_guide: bool = False


@dataclass(frozen=True)
class CategoryModel:
    """View-model for one landing tile and the detail view it opens.

    Attributes:
        key: DOM-safe unique handle (``"<slug>-<index>"``), used as the ``data-category``
            value on both the tile and its section so the JS can pair them.
        name: The raw group name, escaped at render time.
        style: How the category is painted (icon, blurb, gradient).
        cards: The category's feature cards, already in display order.
        actions: Buttons on the category's own header, as ``(op, label, style)`` — see
            :data:`CATEGORY_ACTIONS`. Empty for most categories.
    """

    key: str
    name: str
    style: CategoryStyle
    cards: list[PluginCardModel]
    actions: tuple[tuple[str, str, CategoryStyle], ...] = ()

    @property
    def title(self) -> str:
        """The category's name in the current language (the group name when it has no title)."""
        return tr(self.style.title or self.name)

    @property
    def total(self) -> int:
        """How many features the category holds."""
        return len(self.cards)

    @property
    def on_count(self) -> int:
        """Cards whose switch renders CHECKED — i.e. ``card.enabled``.

        Deliberately NOT ``enabled and active``: the JS recomputes this straight from the
        checked inputs after every toggle, so seeding it from the same fact keeps one source
        of truth and lets a failed enable self-correct (the handler unchecks the input first,
        then recounts).
        """
        return sum(1 for card in self.cards if card.enabled)


def status_text(*, enabled: bool, active: bool) -> str:
    """Human-readable status for a card: active, off, or a failed-enable warning."""
    if enabled and not active:
        return t("failed to enable — see logs", "không bật được — xem log")
    return t("active", "đang chạy") if active else t("off", "tắt")


def category_models(
    groups: list[tuple[str, list[PluginCardModel]]],
    settings_categories: Collection[str] = (),
) -> list[CategoryModel]:
    """Resolve grouped cards into ordered category view-models.

    Args:
        groups: Sections as ``[(group_name, [PluginCardModel])]`` in display order (what
            :func:`omnia.core.manager.group_plugins` produces).
        settings_categories: The groups that have settings sections; each gets
            :data:`CATEGORY_SETTINGS_ACTION` after its own actions.

    Returns:
        One :class:`CategoryModel` per group, in the same order, each carrying the group's
        presentation style (an unlisted group gets the default one).
    """
    return [
        CategoryModel(
            key=_slug(name, index),
            name=name,
            style=category_style(name),
            cards=cards,
            actions=(
                *CATEGORY_ACTIONS.get(name, ()),
                *((CATEGORY_SETTINGS_ACTION,) if name in settings_categories else ()),
            ),
        )
        for index, (name, cards) in enumerate(groups)
    ]


def build_settings_html(
    groups: list[tuple[str, list[PluginCardModel]]],
    *,
    dark: bool,
    view: str = "",
    settings_categories: Collection[str] = (),
) -> str:
    """Build the full settings page HTML, in Omnia's current language.

    Args:
        groups: Sections as ``[(group_name, [PluginCardModel])]`` in display order.
        dark: Render the dark palette (Anki night mode) when True, else the light palette.
        settings_categories: The groups whose category opens a settings window (ADR-041).
        view: The ``data-category`` handle of the category to open on, or ``""`` for the
            landing grid — so switching the language keeps the reader where they were. A
            handle the page does not render opens the landing.

    Returns:
        A complete, self-contained HTML document string.
    """
    categories = category_models(groups, settings_categories)
    shown = view if any(category.key == view for category in categories) else ""
    views = "\n".join(
        _category_view_html(category, shown=category.key == shown)
        for category in categories
    )
    # ``web/settings.html`` is consumed by str.format, so it must never contain a literal
    # brace of its own. The CSS and JS arrive as VALUES, which is why their braces are fine.
    return read_asset(__file__, "web", "settings.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        view="category" if shown else "landing",
        lang=i18n.language(),
        title=html.escape(
            t("Omnia — All-in-One Toolkit", "Omnia — Bộ công cụ đa năng")
        ),
        css=with_tokens(read_asset(__file__, "web", "settings.css")),
        actions=_header_actions_html(),
        landing=_landing_html(categories, hidden=bool(shown)),
        categories=views,
        js=with_i18n(read_assets(__file__, "web", names=_PAGE_JS_PARTS)),
    )


def category_key(group_name: str, rendered: Sequence[str]) -> str:
    """The ``data-category`` handle for a group, as the rendered page spelled it.

    The handle carries the group's POSITION, which is why this takes the groups the page
    ACTUALLY rendered rather than the configured category order. Those two are not the same
    list: ``group_plugins`` drops a group with no plugins in it and skips always-on ones
    entirely, so a configured order of five names can render as four sections — and every index
    after the gap shifts. Deriving the handle from the configured order would then point Back at
    a category that is not there, on exactly the installs where some feature happens to be
    absent.

    Args:
        group_name: The plugin's ``group``.
        rendered: The group names the page was built from, in order.

    Returns:
        The handle, e.g. ``"ai-2"``. An unrendered group gets the end of the list rather than
        an exception; nothing can open its panel anyway, since it has no card to press.
    """
    names = list(rendered)
    index = names.index(group_name) if group_name in names else len(names)
    return _slug(group_name, index)


def _slug(name: str, index: int) -> str:
    """Turn a group name into a DOM-safe handle: ``("AI", 2)`` → ``"ai-2"``.

    The trailing index makes the handle unique by construction (no dedupe pass needed when
    two group names slugify the same), and restricting the charset to ``[a-z0-9-]`` is what
    lets the JS build a ``[data-category="…"]`` selector without escaping a group name that
    could otherwise contain a quote.
    """
    slug = _NON_SLUG.sub("-", name.lower()).strip("-")
    return f"{slug or 'group'}-{index}"


def _style_vars(style: CategoryStyle, index: int | None) -> str:
    """Emit the inline custom properties a tile/section needs: gradient and stagger index.

    ``--i`` drives ``animation-delay: calc(var(--i) * 45ms)`` so a row of tiles or cards
    enters one after another; it is omitted for the category section itself, which enters as
    a whole. The accents are module constants (a ``#rrggbb`` literal or a ``var(--…)``
    reference), never anything plugin-derived.
    """
    parts = [] if index is None else [f"--i:{index}"]
    parts.append(f"--cat-from:{html.escape(style.accent_from)}")
    parts.append(f"--cat-to:{html.escape(style.accent_to)}")
    return f'style="{";".join(parts)}"'


def _icon_html(style: CategoryStyle) -> str:
    """Render a category's icon.

    ``style.icon`` is escaped like everything else, even though today it is a module constant
    of SVG path data whose characters escaping does not touch. Leaving one unescaped hole
    because the value "is trusted" makes the safety a property of who edits the table rather
    than of the code; the day a style becomes configurable, or is read from a plugin, the hole
    is an attribute breakout and nothing here would have changed to warn about it.

    The icon is decorative — the category name sits right beside it — so it is hidden from
    assistive tech rather than labelled. It gets no ``title=``, which would also resurrect the
    raw browser tooltip the (i) popover was built to replace.
    """
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
        f'focusable="false"><path d="{html.escape(style.icon)}"/></svg>'
    )


#: Omnia's own actions, which belong to no feature and therefore to no category. They live on
#: the HEADER ROW rather than among the tiles: the grid is the list of features you turn on, and
#: a tile sitting in it that opens a window instead implies Sync is one of them. Beside the title
#: it reads as what it is — something the whole add-on does. The Sample Library is one: the note
#: types Omnia designs, always there, with no switch (ADR-040).
#:
#: Each keeps the :class:`CategoryStyle` it had as a tile, gradient and all. The icon is the
#: thing people recognise the button by, and a header button is not a reason to redraw it flat.
HEADER_ACTIONS: tuple[tuple[str, str, CategoryStyle], ...] = (
    (
        "sample-library",
        Text("Samples", "Mẫu"),
        CategoryStyle(
            icon=(
                "M2 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H2z "
                "M22 4h-7a3 3 0 0 0-3 3v13a2 2 0 0 1 2-2h8z"
            ),  # open book, as the Samples & study tile had
            blurb=Text(
                "Ready-made note types, their study guides and their features.",
                "Note type dựng sẵn, hướng dẫn học và tính năng của chúng.",
            ),
            accent_from="#14b8a6",
            accent_to="#6366f1",
        ),
    ),
    (
        "sync",
        Text("Sync", "Đồng bộ"),
        CategoryStyle(
            icon=(
                "M4 12a8 8 0 0 1 13.7-5.7L20 8.5M20 4v4.5H15.5"
                "M20 12a8 8 0 0 1-13.7 5.7L4 15.5M4 20v-4.5h4.5"
            ),
            blurb=Text(
                "Copy decks and settings from your other computer.",
                "Chép deck và cài đặt từ máy tính kia của bạn.",
            ),
            accent_from="#0ea5e9",
            accent_to="#6366f1",
        ),
    ),
)


#: Actions that belong to ONE category rather than to a feature in it: a window shared by the
#: category's features. They sit on that category's header, beside its name, so they are found
#: where the features that use them are — and only there, which is what keeps the landing grid a
#: list of features you turn on.
#:
#: The AI settings window is the first: provider choice, keys, usage and the local engines are
#: shared by every AI feature, so they cannot live inside any one of them, and must stay
#: reachable with all of them switched off. Keyed by the group NAME (what a plugin declares);
#: the op is answered by ``SettingsDialog.HANDLERS`` like a header action's.
#:
#: A category with settings sections gets :data:`CATEGORY_SETTINGS_ACTION` besides, derived from
#: the registry rather than listed here.
CATEGORY_ACTIONS: dict[str, tuple[tuple[str, str, CategoryStyle], ...]] = {
    "AI": (
        (
            "ai-settings",
            AI_SETTINGS_WINDOW,
            CategoryStyle(
                icon=(
                    "M4 21v-7 M4 10V3 M12 21v-9 M12 8V3 M20 21v-5 M20 12V3 "
                    "M1 14h6 M9 8h6 M17 16h6"
                ),  # sliders
                blurb=Text(
                    "Providers, keys, usage and local engines for every AI feature.",
                    "Nhà cung cấp, key, mức dùng và engine chạy trên máy cho mọi tính năng AI.",
                ),
                accent_from="#8b5cf6",
                accent_to="#ec4899",
            ),
        ),
    ),
}


#: The "Settings" button of a category that has settings sections — plugins that are settings
#: rather than features (ADR-041). It opens that category's settings window, one tab per
#: section; the button names its category (``data-for``), which the page sends with the op.
CATEGORY_SETTINGS_ACTION: tuple[str, str, CategoryStyle] = (
    "category-settings",
    Text("Settings", "Cài đặt"),
    CategoryStyle(
        icon=(
            "M4 21v-7 M4 10V3 M12 21v-9 M12 8V3 M20 21v-5 M20 12V3 "
            "M1 14h6 M9 8h6 M17 16h6"
        ),  # sliders
        blurb=Text(
            "Settings that apply to every card, each on its own tab.",
            "Các cài đặt áp dụng cho mọi thẻ, mỗi cài đặt một tab.",
        ),
        accent_from="#64748b",
        accent_to="#94a3b8",
    ),
)


def _header_actions_html() -> str:
    """The buttons beside the title: the language switch, then Omnia's own actions."""
    return (
        '<div class="omnia-header-actions">'
        + _language_switch_html()
        + "".join(
            _header_action_html(op, label, style) for op, label, style in HEADER_ACTIONS
        )
        + "</div>"
    )


def _language_switch_html() -> str:
    """EN | VI: Omnia's one interface language, on the header because it is the whole add-on's.

    Each button sends ``set-language`` with its code (``data-op``, not ``data-action``: the
    action handler would send it without the language). The pressed one is the language the
    page was built in. The settings page disables it while a config panel is open, where a
    re-render would throw away unsaved edits. Each button is labelled by its language's own
    name, which is how a reader who cannot read the other language finds theirs.
    """
    current = i18n.language()
    buttons = "".join(
        f'<button type="button" class="omnia-lang-btn" data-op="set-language" '
        f'data-lang="{code}" aria-pressed="{str(code == current).lower()}" '
        f'aria-label="{html.escape(name)}">{label}</button>'
        for code, label, name in i18n.LANGUAGES
    )
    return (
        f'<div class="omnia-lang" role="group" '
        f'aria-label="{html.escape(t("Language", "Ngôn ngữ"))}">{buttons}</div>'
    )


def _header_action_html(
    op: str, label: str, style: CategoryStyle, *, target: str = ""
) -> str:
    """One header button: its icon, its name, and the op it sends.

    ``target`` is the group a category's button belongs to, sent with its op as ``category``
    (``data-for``), so one op serves every category that has the button.

    Marked ``data-action`` rather than ``data-category`` because the JS pairs a category handle
    with the section carrying the same one — an action wearing a category attribute would look
    for a view that does not exist and open nothing at all.

    No ``title`` attribute: the page bans raw browser tooltips (unstyled, slow and untouchable),
    and this button carries its name in the open anyway.
    """
    target_attr = f' data-for="{html.escape(target)}"' if target else ""
    return (
        f'<button type="button" class="omnia-action" data-action="{op}"{target_attr} '
        f"{_style_vars(style, None)}>"
        # The fill sits BEHIND the label and is driven by one custom property. A separate
        # progress bar would need somewhere to live on a header row that has no room for one,
        # and a button that fills up is readable from across the desk.
        '<span class="omnia-action-fill" aria-hidden="true"></span>'
        f'<span class="omnia-action-icon" aria-hidden="true">{_icon_html(style)}</span>'
        f"<span>{html.escape(tr(label))}</span>"
        '<span class="omnia-action-tip" role="status"></span>'
        "</button>"
    )


def _landing_html(categories: list[CategoryModel], *, hidden: bool = False) -> str:
    """Render the landing view: one tile per category (hidden when a category opens first)."""
    tiles = [_tile_html(category, index) for index, category in enumerate(categories)]
    empty = t("No feature plugins are installed.", "Chưa cài tính năng nào.")
    body = (
        f'<div class="omnia-tiles">{"".join(tiles)}</div>'
        if tiles
        else f'<div class="omnia-empty">{html.escape(empty)}</div>'
    )
    return (
        '<section id="omnia-landing" class="omnia-landing omnia-enter"'
        f'{" hidden" if hidden else ""}>{body}</section>'
    )


def _tile_html(category: CategoryModel, index: int) -> str:
    """Render one landing tile — a real ``<button>``, so Enter/Space open it for free."""
    on = " omnia-on" if category.on_count else ""
    return (
        f'<button type="button" class="omnia-tile{on}" '
        f'data-category="{category.key}" data-total="{category.total}" '
        f"{_style_vars(category.style, index)}>"
        f'<span class="omnia-tile-icon" aria-hidden="true">{_icon_html(category.style)}</span>'
        f'<span class="omnia-tile-name">{html.escape(category.title)}</span>'
        f'<span class="omnia-tile-blurb">{html.escape(tr(category.style.blurb))}</span>'
        # The sentence is written HERE and only here; settings.js rewrites the number inside
        # the <b> after a toggle, so the two layers cannot drift into different wordings.
        f'<span class="omnia-tile-count">{_tile_count_html(category)}</span>'
        "</button>"
    )


def _tile_count_html(category: CategoryModel) -> str:
    """ "2 of 5 on" in the current language, the first number wrapped for settings.js.

    Escaped BEFORE the markup goes in, so the sentence's words can never become a tag.
    """
    return (
        html.escape(tr(_TILE_COUNT))
        .replace("{on}", f'<b class="omnia-tile-on">{category.on_count}</b>')
        .replace("{total}", str(category.total))
    )


def _category_view_html(category: CategoryModel, *, shown: bool = False) -> str:
    """Render one category's detail view, hidden until its tile is clicked (or ``shown``)."""
    cards = "\n".join(
        _card_html(card, index) for index, card in enumerate(category.cards)
    )
    name = html.escape(category.title)
    back = html.escape(t("Back", "Quay lại"))
    return (
        f'<section class="omnia-category" data-category="{category.key}" '
        f'aria-label="{name}" {_style_vars(category.style, None)}'
        f'{"" if shown else " hidden"}>'
        '<div class="omnia-cat-head">'
        '<button type="button" class="omnia-back">'
        f'<span class="omnia-back-arrow" aria-hidden="true">←</span>{back}</button>'
        '<div class="omnia-cat-heading">'
        # Focus lands here when the view opens (see settings.js): a heading names the place
        # you just arrived at, where the section would have been announced as a bare region.
        '<h2 class="omnia-cat-name" tabindex="-1">'
        f'<span class="omnia-cat-icon" aria-hidden="true">{_icon_html(category.style)}</span>'
        f"{name}</h2>"
        f'<div class="omnia-cat-blurb">{html.escape(tr(category.style.blurb))}</div>'
        "</div>"
        f"{_category_actions_html(category)}"
        "</div>"
        f'<div class="omnia-cards">{cards}</div>'
        "</section>"
    )


def _category_actions_html(category: CategoryModel) -> str:
    """The category's own buttons, right of its heading, or "" when it has none.

    The same button the header row uses (:func:`_header_action_html`), so it is bound by the
    same ``[data-action]`` handler in settings.js and reads as the same kind of thing. Inside
    the category VIEW only, never on its tile: the tile is itself a ``<button>``, and a button
    inside a button is invalid markup that browsers repair by splitting the tile in two.
    """
    if not category.actions:
        return ""
    return (
        '<div class="omnia-cat-actions">'
        + "".join(
            _header_action_html(op, label, style, target=category.name)
            for op, label, style in category.actions
        )
        + "</div>"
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


def _tip_html(
    tooltip: str, description: str, *, usage: str = "", guide_id: str = ""
) -> str:
    """Render the styled (i) help popover for a card, or "" when there's no extended help.

    The popover is where a reader goes to learn the feature, so it also ends with the plugin's
    one-line ``usage`` under a **How to use** heading and, when its guide ships, a **Details →**
    button opening the full guide window (``guide`` op, ``data-id`` = ``guide_id``). The card
    itself stays as short as it was.

    Only shown when the plugin declares a ``tooltip`` that adds something beyond the inline
    ``description`` (avoids a redundant popover that just repeats the visible text). The body
    is :func:`render_tip`'s headed sections and bullets, inside a body element of its own: when
    a window is too short for the whole popover, settings.js caps THAT element's height and it
    scrolls, while the popover box keeps its arrow (an ``overflow`` on the box would clip it).

    ``div`` rather than ``span`` for both: the popover now holds lists and blocks, which a
    ``span`` may not contain.
    """
    extra = tooltip.strip()
    if extra == description.strip():
        extra = ""
    how = ""
    if usage.strip() or guide_id:
        how = f'<div class="omnia-tip-h">{html.escape(t("How to use", "Cách dùng"))}</div>'
        if usage.strip():
            how += f'<div class="omnia-tip-p">{html.escape(usage.strip())}</div>'
        if guide_id:
            how += (
                f'<button class="omnia-guide" data-id="{html.escape(guide_id)}">'
                f'{html.escape(t("Details →", "Chi tiết →"))}</button>'
            )
        how = f'<div class="omnia-tip-how">{how}</div>'
    if not extra and not how:
        return ""
    more = html.escape(t("More about this feature", "Thêm về tính năng này"))
    return (
        f'<div class="omnia-info" tabindex="0" aria-label="{more}">'
        '<span class="omnia-info-icon">i</span>'
        # A popover holding Details → is interactive, which role="tooltip" may not be.
        f'<div class="omnia-tip" role="{"group" if guide_id else "tooltip"}">'
        f'<div class="omnia-tip-body">{render_tip(extra) if extra else ""}{how}</div>'
        "</div>"
        "</div>"
    )


def _card_html(card: PluginCardModel, index: int) -> str:
    checked = " checked" if card.enabled else ""
    description = tr(card.description)
    # The usage line and the Details button (the guide window) live in the (i) popover.
    tip = _tip_html(
        tr(card.tooltip),
        description,
        usage=tr(card.usage),
        guide_id=card.id if card.has_guide else "",
    )
    failed = " omnia-failed" if (card.enabled and not card.active) else ""
    configure = (
        f'<button class="omnia-configure" data-id="{html.escape(card.id)}">'
        f'{html.escape(t("Configure…", "Thiết lập…"))}</button>'
        if card.configurable
        else ""
    )
    return (
        # `data-progress` on the CARD, not on an inner strip: the whole card is the bar now, and
        # the count beside Configure is a readout of it rather than a thing of its own.
        f'<div class="omnia-card{failed}" data-id="{html.escape(card.id)}" '
        f'data-progress="none" style="--i:{index}">'
        # The fill, first and behind everything. It clips ITSELF rather than the card clipping
        # it: `overflow: hidden` on the card would cut off the (i) popover, which is the bug
        # the config panel's field rows already had once.
        '<div class="omnia-card-fill"><i></i></div>'
        '<div class="omnia-card-text">'
        '<div class="omnia-card-title">'
        f"{html.escape(card.name or card.id)}"
        f"{tip}"
        "</div>"
        f'<div class="omnia-card-desc">{html.escape(description)}</div>'
        f'<div class="omnia-card-status">{html.escape(status_text(enabled=card.enabled, active=card.active))}</div>'
        "</div>"
        '<div class="omnia-card-actions">'
        # How far a background job has got, directly above Configure. Built empty for every card
        # and filled by JS from whatever the plugin publishes under "<id>.progress" — a card
        # whose plugin has no such service never shows it, so nothing here knows which plugins
        # have jobs.
        '<div class="omnia-card-job">'
        '<span class="omnia-card-job-text"></span>'
        # No native `title=`: this page uses its own popovers throughout, and a test pins that
        # (a native tooltip looks nothing like the rest and cannot be styled). "Stop" beside a
        # running count needs no explaining anyway.
        f'<button class="omnia-card-job-stop" data-stop="{html.escape(card.id)}">'
        f'{html.escape(t("Stop", "Dừng"))}</button>'
        "</div>"
        '<div class="omnia-card-controls">'
        f"{configure}"
        '<label class="omnia-switch">'
        f'<input type="checkbox" data-id="{html.escape(card.id)}"{checked}>'
        '<span class="omnia-slider"></span>'
        "</label>"
        "</div>"
        "</div>"
        "</div>"
    )
