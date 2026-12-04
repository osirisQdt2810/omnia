"""Tests for the pure settings-page HTML builder (no Qt/aqt)."""

from __future__ import annotations

import json
import re
import shutil

import pytest

from omnia.core.plugin import Band, Bands, ConfigField
from omnia.gui.settings.categories import CATEGORY_STYLES, DEFAULT_CATEGORY_STYLE
from omnia.gui.settings.html import (
    CATEGORY_ACTIONS,
    CATEGORY_SETTINGS_ACTION,
    HEADER_ACTIONS,
    PluginCardModel,
    build_settings_html,
    category_key,
    category_models,
    render_tip,
    status_text,
)

_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)


def _card(
    plugin_id: str,
    *,
    name: str = "Name",
    description: str = "Desc",
    tooltip: str = "",
    enabled: bool = False,
    active: bool = False,
    configurable: bool = False,
    usage: str = "",
    has_guide: bool = False,
) -> PluginCardModel:
    return PluginCardModel(
        id=plugin_id,
        name=name,
        description=description,
        tooltip=tooltip,
        enabled=enabled,
        active=active,
        configurable=configurable,
        usage=usage,
        has_guide=has_guide,
    )


def _page_js(html: str) -> str:
    """The page's inlined script ONLY.

    Searching the whole document for a JS snippet is how an assertion becomes theatre: the
    stylesheet contains the same selector strings (``.omnia-tile``, ``.omnia-back``,
    ``.omnia-switch input:checked``), so those substrings are present whether or not any
    script is.
    """
    return html.split("<script>", 1)[1].split("</script>", 1)[0]


def _css_rule(css: str, selector: str) -> str:
    """The declarations of the ONE rule whose selector list starts with ``selector``."""
    match = re.search(re.escape(selector) + r"[^{,]*\{([^}]*)\}", css)
    assert match, f"no rule found for {selector}"
    return match.group(1)


def _css_block(css: str, selector: str) -> str:
    """The declarations of the rule whose WHOLE selector list is exactly ``selector``.

    :func:`_css_rule` matches a prefix, which cannot tell ``.omnia-card`` from ``.omnia-cards``.
    """
    match = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert match, f"no rule found for {selector}"
    return match.group(1)


def _page_css(html: str) -> str:
    """The page's inlined stylesheet, with comments stripped.

    The comments explain the very rules the assertions below pin (why the fill mode is not
    forwards, why [hidden] is spelled out), so a naive substring search would match the
    explanation instead of the code.
    """
    css = html.split("<style>", 1)[1].split("</style>", 1)[0]
    return _CSS_COMMENT.sub("", css)


class TestStatusText:
    def test_active_when_running(self):
        assert status_text(enabled=True, active=True) == "active"

    def test_off_when_disabled(self):
        assert status_text(enabled=False, active=False) == "off"

    def test_failed_when_enabled_but_inactive(self):
        assert "failed to enable" in status_text(enabled=True, active=False)


class TestCategoryModels:
    def test_group_order_is_preserved(self):
        groups = [("Reviewing", [_card("a")]), ("AI", [_card("b")])]
        assert [c.name for c in category_models(groups)] == ["Reviewing", "AI"]

    def test_keys_are_dom_safe_and_unique_for_colliding_names(self):
        groups = [("My Stuff", [_card("a")]), ("My-Stuff", [_card("b")])]
        keys = [c.key for c in category_models(groups)]
        assert keys == ["my-stuff-0", "my-stuff-1"]
        assert all(re.fullmatch(r"[a-z0-9-]+", key) for key in keys)

    def test_key_survives_a_name_with_no_usable_characters(self):
        assert category_models([("…", [])])[0].key == "group-0"

    def test_counts_come_from_the_cards(self):
        cards = [_card("a", enabled=True), _card("b"), _card("c", enabled=True)]
        model = category_models([("Reviewing", cards)])[0]
        assert (model.on_count, model.total) == (2, 3)

    def test_a_failed_enable_still_counts_as_on(self):
        # It renders CHECKED, and the JS recounts from the checked inputs — seeding from
        # `enabled` keeps both sides telling the same story.
        model = category_models([("AI", [_card("a", enabled=True, active=False)])])[0]
        assert model.on_count == 1

    def test_known_group_gets_its_style_and_unknown_gets_the_default(self):
        models = category_models([("AI", []), ("Sync", [])])
        assert models[0].style is CATEGORY_STYLES["AI"]
        assert models[1].style is DEFAULT_CATEGORY_STYLE

    def test_empty_input_yields_no_categories(self):
        assert category_models([]) == []


class TestLandingView:
    def test_one_tile_per_category(self):
        html = build_settings_html(
            [("Reviewing", [_card("auto_flip")]), ("AI", [_card("smart_notes")])],
            dark=False,
        )
        # Two categories, each appearing as a tile and as the section it opens — and nothing
        # else. Omnia's own actions are not categories and are not tiles; they sit on the header
        # row, because a tile in this grid that opens a window instead of a section implies it
        # is one of the features you turn on.
        assert html.count('<button type="button" class="omnia-tile') == 2
        assert 'data-category="reviewing-0"' in html
        assert 'data-category="ai-1"' in html

    def test_omnias_own_action_sits_on_the_header_row_not_in_the_grid(self):
        html = build_settings_html([("Reviewing", [_card("auto_flip")])], dark=False)

        assert 'class="omnia-header-actions"' in html
        assert 'data-action="sync"' in html
        # Beside the title, before the grid opens — and never inside the tiles.
        assert html.index('data-action="sync"') < html.index(
            'data-category="reviewing-0"'
        )
        assert 'class="omnia-tile" data-action' not in html
        # NOT data-category: the JS pairs a category handle with the section carrying the same
        # one, so an action wearing that attribute would look for a view that does not exist.
        assert 'data-action="sync" data-category' not in html

    def test_the_script_binds_actions_by_attribute_not_by_where_they_sit(self):
        # The wiring this pins: the handler used to be bound to `.omnia-tile`, so the moment Sync
        # became a header button instead of a tile the click stopped reaching Python — a live,
        # visible control that silently did nothing, with every test still green.
        html = build_settings_html([("Reviewing", [_card("auto_flip")])], dark=False)

        assert 'querySelectorAll("[data-action]")' in html
        assert '<section class="omnia-category" data-action' not in html

    def test_tile_carries_the_name_blurb_and_counts(self):
        html = build_settings_html(
            [("AI", [_card("a", enabled=True), _card("b")])], dark=False
        )
        assert ">AI</span>" in html
        assert CATEGORY_STYLES["AI"].blurb in html
        assert '<b class="omnia-tile-on">1</b> of 2 on' in html
        assert 'data-total="2"' in html

    def test_tile_with_something_on_is_marked(self):
        on = build_settings_html([("AI", [_card("a", enabled=True)])], dark=False)
        off = build_settings_html([("AI", [_card("a")])], dark=False)
        assert '<button type="button" class="omnia-tile omnia-on"' in on
        assert '<button type="button" class="omnia-tile"' in off

    def test_landing_is_visible_and_everything_else_is_hidden(self):
        html = build_settings_html(
            [("Reviewing", [_card("a")]), ("AI", [_card("b")])], dark=False
        )
        assert '<section id="omnia-landing" class="omnia-landing omnia-enter">' in html
        # Both category sections AND the config panel. Counted rather than named so a third
        # view added without being hidden shows up here as an off-by-one rather than as a
        # section that is simply always on screen under the landing.
        assert html.count("hidden>") == 3
        assert '<section class="omnia-config" id="omnia-config" hidden>' in html
        assert 'data-view="landing"' in html

    def test_tiles_carry_a_stagger_index(self):
        html = build_settings_html(
            [("Reviewing", [_card("a")]), ("AI", [_card("b")])], dark=False
        )
        assert "--i:0;--cat-from:" in html
        assert "--i:1;--cat-from:" in html

    def test_no_plugins_still_shows_what_omnia_itself_offers(self):
        # The empty state was written when the grid was only ever plugin groups. An Omnia-level
        # feature belongs to no plugin, so "no feature plugins are installed" is no longer the
        # same statement as "there is nothing here".
        html = build_settings_html([], dark=False)

        # What Omnia itself does is still reachable...
        assert 'data-action="sync"' in html
        # ...and the grid says plainly that the rest is missing, rather than being blank.
        assert "No feature plugins are installed." in html
        # Counted on the rendered MARKUP — `data-category="` also appears inside settings.js,
        # which the page inlines, so a bare substring search can never be zero.
        assert html.count('<button type="button" class="omnia-tile') == 0
        assert html.count('<section class="omnia-category"') == 0

    def test_data_total_matches_the_switches_the_view_renders(self):
        # refreshCount divides the live checked count by this attribute; if they ever disagree
        # the tile reads "3 of 2 on" forever and nothing else notices.
        html = build_settings_html(
            [("AI", [_card("a"), _card("b"), _card("c")])], dark=False
        )
        assert 'data-total="3"' in html
        assert html.count('<input type="checkbox"') == 3

    def test_an_unlisted_group_renders_its_theme_variable_accents_intact(self):
        # The default style's accents are var() references, the only values that go through
        # html.escape and still have to survive as CSS.
        html = build_settings_html([("Sync", [_card("a")])], dark=False)
        assert "--cat-from:var(--accent);--cat-to:var(--accent-2)" in html

    def test_colliding_group_names_stay_paired_end_to_end(self):
        html = build_settings_html(
            [("My Stuff", [_card("a")]), ("My-Stuff", [_card("b")])], dark=False
        )
        assert html.count('data-category="my-stuff-0"') == 2
        assert html.count('data-category="my-stuff-1"') == 2

    def test_group_name_is_escaped_in_the_tile(self):
        html = build_settings_html([("<b>AI</b>", [_card("a")])], dark=False)
        assert "<b>AI</b>" not in html
        assert "&lt;b&gt;AI&lt;/b&gt;" in html


class TestCategoryView:
    def test_each_category_gets_a_view_paired_to_its_tile(self):
        html = build_settings_html(
            [("Reviewing", [_card("auto_flip")]), ("AI", [_card("smart_notes")])],
            dark=False,
        )
        assert html.count('<section class="omnia-category"') == 2
        for key in ("reviewing-0", "ai-1"):
            assert html.count(f'data-category="{key}"') == 2  # the tile and its view

    def test_every_view_has_a_back_button_and_a_heading(self):
        html = build_settings_html(
            [("Reviewing", [_card("a")]), ("AI", [_card("b")])], dark=False
        )
        assert html.count('<button type="button" class="omnia-back">') == 2
        # The heading is the focus target when the view opens, so it must stay focusable.
        assert html.count('<h2 class="omnia-cat-name" tabindex="-1">') == 2

    def test_all_cards_of_all_categories_are_rendered(self):
        html = build_settings_html(
            [
                ("Reviewing", [_card("auto_flip", name="Auto Flip")]),
                ("AI", [_card("smart_notes", name="Smart Notes")]),
            ],
            dark=False,
        )
        assert "Auto Flip" in html
        assert "Smart Notes" in html

    def test_cards_carry_a_stagger_index(self):
        html = build_settings_html([("AI", [_card("a"), _card("b")])], dark=False)
        assert 'style="--i:0"' in html
        assert 'style="--i:1"' in html

    def test_view_carries_the_gradient_but_no_stagger_of_its_own(self):
        # The section enters as a whole; only its cards stagger.
        html = build_settings_html([("AI", [_card("a")])], dark=False)
        assert f'style="--cat-from:{CATEGORY_STYLES["AI"].accent_from}' in html

    def test_every_group_and_plugin_appears_in_the_document(self):
        groups = [
            ("Reviewing", [_card("auto_flip", name="Auto Flip")]),
            ("Grading", [_card("overdue_guard", name="Overdue Guard")]),
        ]
        html = build_settings_html(groups, dark=False)
        assert "Reviewing" in html
        assert "Grading" in html
        assert "Auto Flip" in html
        assert "Overdue Guard" in html


class TestCards:
    def test_header_and_subtitle_present(self):
        html = build_settings_html([], dark=False)
        assert "Omnia — All-in-One Toolkit" in html
        assert "changes apply immediately" in html

    def test_dark_flag_selects_dark_body_class(self):
        assert "omnia-dark" in build_settings_html([], dark=True)
        assert "omnia-light" in build_settings_html([], dark=False)

    def test_enabled_card_has_checked_switch(self):
        html = build_settings_html(
            [("Reviewing", [_card("auto_flip", enabled=True)])], dark=False
        )
        assert '<input type="checkbox" data-id="auto_flip" checked>' in html

    def test_disabled_card_has_an_unchecked_switch(self):
        html = build_settings_html([("Reviewing", [_card("auto_flip")])], dark=False)
        assert '<input type="checkbox" data-id="auto_flip">' in html

    def test_configurable_card_has_configure_button(self):
        html = build_settings_html(
            [("AI", [_card("smart_notes", configurable=True)])], dark=False
        )
        assert '<button class="omnia-configure"' in html
        assert 'data-id="smart_notes"' in html

    def test_non_configurable_card_has_no_configure_button(self):
        # The ``.omnia-configure`` CSS rule is always defined; only the <button> element is
        # conditional, so assert on the element, not the class name.
        html = build_settings_html(
            [("Reviewing", [_card("auto_flip", configurable=False)])], dark=False
        )
        assert '<button class="omnia-configure"' not in html

    def test_no_info_popover_without_tooltip(self):
        # No extended tooltip → description shown inline, no (i) popover (nothing to add).
        html = build_settings_html(
            [("Grading", [_card("x", description="the desc", tooltip="")])],
            dark=False,
        )
        assert "the desc" in html
        assert 'class="omnia-info"' not in html  # markup, not the CSS rule

    def test_info_popover_rendered_when_tooltip_present(self):
        html = build_settings_html(
            [("Grading", [_card("x", tooltip="cooperates with the other one")])],
            dark=False,
        )
        assert "cooperates with the other one" in html
        assert 'class="omnia-info"' in html
        assert 'class="omnia-tip"' in html
        # Nothing on the page may carry a raw browser title= attribute — not the cards, and
        # not the tiles, back buttons or icons the redesign added.
        assert 'title="' not in html

    def test_info_popover_suppressed_when_tooltip_equals_description(self):
        # A tooltip that just repeats the visible description adds nothing → no popover.
        html = build_settings_html(
            [("Grading", [_card("x", description="same text", tooltip="same text")])],
            dark=False,
        )
        assert 'class="omnia-info"' not in html

    def test_tooltip_newlines_become_line_breaks(self):
        html = build_settings_html(
            [("Grading", [_card("x", tooltip="line one\nline two")])],
            dark=False,
        )
        assert "line one<br>line two" in html

    def test_failed_enable_marks_card(self):
        html = build_settings_html(
            [("Reviewing", [_card("x", enabled=True, active=False)])], dark=False
        )
        assert '<div class="omnia-card omnia-failed"' in html

    def test_html_is_escaped(self):
        html = build_settings_html(
            [("Grading", [_card("x", name="<b>hax</b>", description="a & b")])],
            dark=False,
        )
        assert "<b>hax</b>" not in html
        assert "&lt;b&gt;hax&lt;/b&gt;" in html
        assert "a &amp; b" in html


def _one_card(html: str, plugin_id: str) -> str:
    """The markup of the card for ``plugin_id`` only (cards do not nest)."""
    start = html.index(f'<div class="omnia-card" data-id="{plugin_id}"')
    after = re.compile(r'<div class="omnia-card(?: omnia-failed)?" data-id=').search(
        html, start + 1
    )
    return html[start : after.start() if after else len(html)]


class TestCardGuide:
    """How to use + Details live in the card's (i) popover; the card itself stays short."""

    def test_the_usage_line_is_the_popovers_last_section(self):
        html = build_settings_html(
            [
                (
                    "Grading",
                    [
                        _card(
                            "x", tooltip="**What it is**\n- A thing.", usage="Type it."
                        )
                    ],
                )
            ],
            dark=False,
        )
        tip = _one_card(html, "x")
        tip = tip[tip.index('class="omnia-tip"') :]

        assert '<div class="omnia-tip-h">How to use</div>' in tip
        assert '<div class="omnia-tip-p">Type it.</div>' in tip
        assert tip.index("What it is") < tip.index("How to use")

    def test_no_usage_line_on_the_card_itself(self):
        html = build_settings_html(
            [("Grading", [_card("x", usage="Type it.")])], dark=False
        )
        card = _one_card(html, "x")
        body = card.replace(
            card[
                card.index('<div class="omnia-info"') : card.index(
                    '<div class="omnia-card-desc">'
                )
            ],
            "",
        )

        assert "Type it." not in body
        assert 'class="omnia-card-usage"' not in html

    def test_a_usage_line_alone_still_gets_a_popover(self):
        html = build_settings_html(
            [("Grading", [_card("x", usage="Do it.")])], dark=False
        )

        assert 'class="omnia-info"' in _one_card(html, "x")

    def test_no_popover_without_tooltip_usage_or_guide(self):
        html = build_settings_html([("Grading", [_card("x")])], dark=False)

        assert 'class="omnia-info"' not in _one_card(html, "x")

    def test_the_usage_line_is_escaped(self):
        html = build_settings_html(
            [("Grading", [_card("x", usage="<script>x()</script> & go")])],
            dark=False,
        )

        assert "<script>x()</script>" not in html
        assert "&lt;script&gt;x()&lt;/script&gt; &amp; go" in html

    def test_details_sits_in_the_popover_only_when_the_guide_ships(self):
        html = build_settings_html(
            [
                (
                    "Grading",
                    [
                        _card("a", has_guide=True, configurable=True),
                        _card("b", usage="u"),
                    ],
                )
            ],
            dark=False,
        )
        card = _one_card(html, "a")
        tip = card[
            card.index('class="omnia-tip"') : card.index(
                '<div class="omnia-card-desc">'
            )
        ]

        assert '<button class="omnia-guide" data-id="a">Details →</button>' in tip
        controls = card[card.index('<div class="omnia-card-controls">') :]
        assert 'class="omnia-guide"' not in controls
        assert 'class="omnia-guide"' not in _one_card(html, "b")

    def test_the_details_id_is_escaped(self):
        html = build_settings_html(
            [("Grading", [_card('x"><i>', has_guide=True)])], dark=False
        )

        assert 'data-id="x&quot;&gt;&lt;i&gt;">Details →</button>' in html

    def test_no_native_tooltip_on_the_new_markup(self):
        html = build_settings_html(
            [("Grading", [_card("x", usage="Do it.", has_guide=True)])], dark=False
        )

        assert 'title="' not in html

    def test_details_wears_the_configure_button_style(self):
        css = _page_css(build_settings_html([], dark=False))

        assert ".omnia-configure, .omnia-guide {" in css
        assert ".omnia-tip .omnia-guide {" in css

    def test_the_popover_stays_open_while_details_has_keyboard_focus(self):
        css = _page_css(build_settings_html([], dark=False))

        assert ".omnia-info:focus-within .omnia-tip {" in css
        assert ".omnia-info:focus .omnia-tip" not in css

    def test_a_popover_with_details_is_a_group_not_a_tooltip(self):
        html = build_settings_html(
            [("Grading", [_card("a", has_guide=True), _card("b", usage="u")])],
            dark=False,
        )

        assert 'class="omnia-tip" role="group"' in _one_card(html, "a")
        assert 'class="omnia-tip" role="tooltip"' in _one_card(html, "b")

    def test_the_page_sends_the_guide_op_with_the_card_id(self):
        js = _page_js(build_settings_html([], dark=False))

        assert '.querySelectorAll(".omnia-guide")' in js
        assert 'send("guide", {id: btn.getAttribute("data-id")}' in js
        assert "event.stopPropagation()" in js

    def test_the_dialog_answers_the_guide_op(self):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import HANDLERS, SettingsDialog

        assert HANDLERS["guide"] == "_on_guide"
        assert callable(getattr(SettingsDialog, "_on_guide", None))

    def test_the_card_carries_the_plugins_usage_and_whether_its_guide_ships(self):
        from types import SimpleNamespace

        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.core.plugin import FeaturePlugin
        from omnia.gui.settings.dialog import SettingsDialog

        class _Plugin(FeaturePlugin):
            id = "typed_accuracy"
            usage = "Type the answer."
            guide = "typed-accuracy"

        shipped = {"typed-accuracy"}
        dialog = SimpleNamespace(
            _manager=SimpleNamespace(
                config=SimpleNamespace(is_enabled=lambda _id: True),
                is_active=lambda _id: True,
            ),
            _guide_catalog=SimpleNamespace(has=lambda slug: slug in shipped),
        )

        card = SettingsDialog._card(dialog, _Plugin())
        assert (card.usage, card.has_guide) == ("Type the answer.", True)

        shipped.clear()
        assert not SettingsDialog._card(dialog, _Plugin()).has_guide

        _Plugin.guide = ""
        shipped.add("")
        assert not SettingsDialog._card(dialog, _Plugin()).has_guide


class TestTipMarkup:
    """The popover's tiny markdown subset: headings, bullets, paragraphs — and nothing else."""

    def test_a_bold_only_line_is_a_heading(self):
        assert (
            render_tip("**What it is**") == '<div class="omnia-tip-h">What it is</div>'
        )

    def test_consecutive_bullets_become_one_list(self):
        html = render_tip("- one\n- two")
        assert html == '<ul class="omnia-tip-list"><li>one</li><li>two</li></ul>'

    def test_a_blank_line_splits_a_list_into_two(self):
        assert render_tip("- one\n\n- two").count("<ul") == 2

    def test_plain_lines_form_a_paragraph_with_line_breaks(self):
        assert render_tip("a\nb") == '<div class="omnia-tip-p">a<br>b</div>'

    def test_sections_render_in_order(self):
        html = render_tip("**What it is**\n- a thing\n\n**Example**\nA case.")
        assert html == (
            '<div class="omnia-tip-h">What it is</div>'
            '<ul class="omnia-tip-list"><li>a thing</li></ul>'
            '<div class="omnia-tip-h">Example</div>'
            '<div class="omnia-tip-p">A case.</div>'
        )

    def test_inline_bold_inside_a_bullet(self):
        assert "<li><b>Interval</b> — the gap</li>" in render_tip(
            "- **Interval** — the gap"
        )

    def test_markup_in_the_text_is_escaped_everywhere(self):
        html = render_tip(
            '**<script>x</script>**\n- <img src=x onerror=1>\n<b>raw</b> & "q"'
        )
        assert "<script>" not in html
        assert "<img" not in html
        assert "<b>raw</b>" not in html
        assert "&lt;script&gt;x&lt;/script&gt;" in html
        assert "&lt;img src=x onerror=1&gt;" in html
        assert "&lt;b&gt;raw&lt;/b&gt; &amp; &quot;q&quot;" in html

    def test_bold_markers_cannot_smuggle_a_tag(self):
        # The bold is applied to ESCAPED text, so its contents stay text.
        assert render_tip("- **<i>x</i>**") == (
            '<ul class="omnia-tip-list"><li><b>&lt;i&gt;x&lt;/i&gt;</b></li></ul>'
        )

    def test_a_dash_without_a_space_is_not_a_bullet(self):
        assert render_tip("-5 days") == '<div class="omnia-tip-p">-5 days</div>'

    def test_the_card_popover_carries_the_rendered_sections(self):
        html = build_settings_html(
            [("Grading", [_card("x", tooltip="**What it is**\n- a thing")])],
            dark=False,
        )
        assert (
            '<div class="omnia-tip" role="tooltip"><div class="omnia-tip-body">'
            '<div class="omnia-tip-h">What it is</div>'
        ) in html


def _tip_sections(tooltip: str) -> list[tuple[str, list[str]]]:
    """A tooltip as ``[(heading, [its lines])]``, read the way :func:`render_tip` reads it."""
    sections: list[tuple[str, list[str]]] = []
    for raw in tooltip.strip().splitlines():
        line = raw.strip()
        heading = re.fullmatch(r"\*\*([^*]+)\*\*", line)
        if heading:
            sections.append((heading.group(1), []))
        elif line:
            assert sections, f"text before the first heading: {line!r}"
            sections[-1][1].append(line)
    return sections


#: Every heading a popover may use, in the order they may appear. "What it does" may carry a
#: suffix ("… on your cards") for a feature that acts in the reviewer.
_TIP_HEADINGS = ("What it is", "What it does", "Example", "Tips", "Terms")


def _heading_rank(heading: str) -> int:
    for rank, known in enumerate(_TIP_HEADINGS):
        if heading == known or (known == "What it does" and heading.startswith(known)):
            return rank
    raise AssertionError(f"unknown popover heading: {heading!r}")


class TestEveryPluginTooltipIsStructured:
    """Every registered plugin's popover reads alike: headed sections, bullets, an example.

    A paragraph blob is what the popovers were before; a learner reported them as unreadable.
    Pinned per plugin, so a new plugin that writes one fails here rather than in review.
    """

    @pytest.fixture(scope="class")
    def plugins(self) -> list:
        import omnia.plugins  # noqa: F401 - the import is what runs every @register
        from omnia.core.registry import FEATURE_REGISTRY

        return [cls() for cls in FEATURE_REGISTRY.values()]

    def test_every_plugin_has_a_tooltip(self, plugins):
        missing = [plugin.id for plugin in plugins if not plugin.tooltip.strip()]
        assert not missing, f"no (i) help: {missing}"

    def test_it_opens_with_what_it_is_then_what_it_does_then_an_example(self, plugins):
        for plugin in plugins:
            headings = [heading for heading, _ in _tip_sections(plugin.tooltip)]
            assert headings[0] == "What it is", plugin.id
            assert headings[1].startswith("What it does"), plugin.id
            assert "Example" in headings, plugin.id

    def test_headings_are_known_unique_and_in_order(self, plugins):
        for plugin in plugins:
            ranks = [_heading_rank(h) for h, _ in _tip_sections(plugin.tooltip)]
            assert ranks == sorted(set(ranks)), plugin.id

    def test_what_it_is_and_what_it_does_are_bullets(self, plugins):
        for plugin in plugins:
            for heading, lines in _tip_sections(plugin.tooltip)[:2]:
                assert lines, f"{plugin.id}: {heading!r} is empty"
                assert all(
                    line.startswith("- ") for line in lines
                ), f"{plugin.id}: {heading!r} should be bullets"

    def test_no_section_is_empty(self, plugins):
        for plugin in plugins:
            for heading, lines in _tip_sections(plugin.tooltip):
                assert lines, f"{plugin.id}: {heading!r} has nothing under it"

    def test_no_bullet_glyphs_left_from_the_old_format(self, plugins):
        # "•" lines render as paragraphs, not a list: the old blobs' bullets must be "- " now.
        for plugin in plugins:
            assert "•" not in plugin.tooltip, plugin.id

    def test_it_says_more_than_the_card_already_does(self, plugins):
        # A tooltip equal to the description renders no (i) at all.
        for plugin in plugins:
            assert plugin.tooltip.strip() != plugin.description.strip(), plugin.id


class TestPageAssets:
    """Weak string assertions on the inlined JS/CSS.

    They cannot prove the page behaves — that is what the CDP run in the PR does — but they
    are the only headless guard for the handful of rules that are easy to break silently and
    expensive to notice, so each one pins a rule with a comment saying which. Every assertion
    is scoped to the asset that is supposed to carry it (:func:`_page_js` / :func:`_page_css`);
    searching the whole document instead lets the stylesheet satisfy a claim about the script.
    """

    def test_toggle_and_configure_ops_wired_in_js(self):
        js = _page_js(build_settings_html([], dark=False))
        assert 'send("toggle"' in js  # toggle op posted from the switch
        assert 'send("configure"' in js  # configure op posted from the button

    def test_view_switching_is_wired_in_js(self):
        js = _page_js(build_settings_html([], dark=False))
        assert ".omnia-tile" in js
        assert ".omnia-back" in js
        assert '"Escape"' in js

    def test_js_recounts_from_the_checked_switches(self):
        # A cached number would drift the moment an enable failed and bounced back off.
        assert ".omnia-switch input:checked" in _page_js(
            build_settings_html([], dark=False)
        )

    def test_js_writes_only_the_number_not_the_sentence(self):
        # The wording is Python's, rendered once; JS that rebuilt the sentence could drift.
        js = _page_js(build_settings_html([], dark=False))
        assert ".omnia-tile-on" in js
        assert '" of "' not in js

    def test_configure_pushes_the_new_card_state_back_in(self):
        # A reload can fail, and there is no re-render to lean on; Qt calls this.
        assert "setCardState" in _page_js(build_settings_html([], dark=False))

    def test_hidden_views_are_explicitly_display_none(self):
        css = _page_css(build_settings_html([], dark=False))
        assert re.search(r"\[hidden\][^{]*\{\s*display:\s*none", css)

    def test_every_entrance_rule_fills_backwards(self):
        # Asserted PER RULE. "backwards appears in the stylesheet" passes even when the one
        # rule that matters — the card stagger — has been switched to `both`, which is exactly
        # the change that kills the hover lift.
        css = _page_css(build_settings_html([], dark=False))
        assert "@keyframes" in css
        for selector in (
            ".omnia-landing.omnia-enter",
            ".omnia-category.omnia-enter",
            ".omnia-category.omnia-enter .omnia-card",
        ):
            rule = _css_rule(css, selector)
            assert "backwards" in rule, selector
            assert "forwards" not in rule, selector
            assert " both" not in rule, selector

    def test_reduced_motion_is_honoured(self):
        css = _page_css(build_settings_html([], dark=False))
        assert "prefers-reduced-motion" in css

    def test_every_custom_property_used_is_one_that_is_defined(self):
        """A `var(--name)` nobody defines resolves to nothing, silently.

        Not a hypothetical: the plugin-card progress bar shipped painted with
        `linear-gradient(90deg, var(--accent-from), var(--accent-to))`, and this page's palette
        calls them `--accent` and `--accent-2`. The gradient was transparent — the bar was there,
        the width was right, the count was right, and there was nothing to see. No unit test
        could tell, because nothing was wrong with any value; only a screenshot showed it.

        Two other producers are legitimate and neither is in the sheet, so both are looked for
        where they actually are: Python writes the per-category accents into an inline `style`
        attribute, and JS sets the ones that carry a live number.
        """
        import re

        html_page = build_settings_html(
            [("Reviewing", [_card("a")]), ("AI", [_card("b")])], dark=False
        )
        css = _page_css(html_page)
        set_from_js = {"--progress", "--fill", "--i", "--band-t"}
        set_inline_by_python = set(re.findall(r"(--[a-z0-9-]+)\s*:", html_page))
        defined = (
            set(re.findall(r"(--[a-z0-9-]+)\s*:", css))
            | set_from_js
            | set_inline_by_python
        )
        used = set(re.findall(r"var\(\s*(--[a-z0-9-]+)", css))

        assert not (used - defined), f"undefined: {sorted(used - defined)}"

    def test_the_hovered_card_rises_above_its_siblings(self):
        # The Word Mastery popover was painted UNDER the next card: every card's text layer
        # sits at z-index 1, so a later card wins. The hovered/focused card must go higher —
        # but stay under the sticky header, which the popover placement avoids instead.
        css = _page_css(build_settings_html([], dark=False))

        def z_index(selector: str) -> int:
            rule = _css_block(css, selector)
            return int(re.search(r"z-index:\s*(\d+)", rule).group(1))

        lifted = z_index(".omnia-card:hover, .omnia-card:focus-within")
        layer = z_index(
            ".omnia-card > .omnia-card-text,\n.omnia-card > .omnia-card-actions"
        )
        assert layer < lifted < z_index(".omnia-header")

    def test_the_card_never_clips_its_popover(self):
        css = _page_css(build_settings_html([], dark=False))
        assert "overflow" not in _css_block(css, ".omnia-card")

    def test_the_popover_is_placed_inside_the_window_by_script(self):
        js = _page_js(build_settings_html([], dark=False))
        assert "omnia-tip-above" in js  # flips above when there is no room below
        assert "--tip-dx" in js  # nudged back inside the window's side edges
        assert "omnia-tip-pinned" in js  # slid inside the window when neither side fits
        assert (
            "maxHeight" in js
        )  # scrolls only when the window is shorter than the popover
        assert ".omnia-header" in js  # an upward popover stops at the sticky header

    def test_the_popover_width_stays_readable(self):
        css = _page_css(build_settings_html([], dark=False))
        rule = _css_block(css, ".omnia-tip")
        width = int(re.search(r"max-width:\s*min\((\d+)px", rule).group(1))
        assert 360 <= width <= 420

    def test_the_page_is_drawn_on_omnias_tokens(self):
        css = _page_css(build_settings_html([], dark=False))

        # The tokens first, so the page's own rules read them; the page names no palette.
        assert css.index("--canvas:") < css.index(".omnia-shell {")
        assert "--bg-top" not in css and "--card-top" not in css

    def test_no_control_wears_a_gradient(self):
        # One accent, flat (UI_DESIGN §4): the only gradients left draw a value — the slider's
        # filled share and the hatching of a band switched off — never a control's paint.
        css = _page_css(build_settings_html([], dark=False))
        painted = {
            selector.strip()
            for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
            if "gradient(" in body
        }

        assert painted == {
            ".omnia-range::-webkit-slider-runnable-track",
            '.omnia-bands-seg[aria-pressed="false"]::before',
        }

    def test_nothing_lifts_on_hover(self):
        css = _page_css(build_settings_html([], dark=False))
        hovers = [
            body
            for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
            if ":hover" in selector
        ]

        assert hovers
        assert not [body for body in hovers if "transform" in body]

    def test_no_stylesheet_rule_is_left_without_a_producer(self):
        # The flat-list markup that wore `omnia-section` is gone. The name came back for the
        # config panel's field groups, so its rules must have that producer, not linger.
        page = build_settings_html([], dark=False)
        assert ".omnia-section" in _page_css(page)
        assert 'el("section", "omnia-section")' in _page_js(page)


class TestEveryTileIsWiredToSomething:
    """An advertised control that does nothing is worse than one that is not there."""

    @staticmethod
    def _dialog():
        """The dialog CLASS, never an instance — there is no Qt here to build one with."""
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import HANDLERS, SettingsDialog

        return HANDLERS, SettingsDialog

    def test_every_action_tile_has_a_handler_on_the_dialog(self):
        # WebDialog drops a message whose op it does not know, without a word — no dialog, no
        # error, no log line. The Sync tile shipped that way: rendered, clickable, inert.
        HANDLERS, SettingsDialog = self._dialog()

        for op, name, _icon in HEADER_ACTIONS:
            assert (
                op in HANDLERS
            ), f"the {name} tile sends {op!r} and nothing answers it"
            assert callable(getattr(SettingsDialog, HANDLERS[op], None))

    def test_the_handler_map_names_methods_that_exist(self):
        HANDLERS, SettingsDialog = self._dialog()

        for op, method in HANDLERS.items():
            assert hasattr(SettingsDialog, method), f"{op!r} names a missing {method}"


class TestACategoryCarriesItsOwnActions:
    """The AI category's "Settings" button: on that category's header, and nowhere else."""

    @staticmethod
    def _page() -> str:
        return build_settings_html(
            [("Reviewing", [_card("a")]), ("AI", [_card("smart_notes")])], dark=False
        )

    @staticmethod
    def _section(html: str, key: str) -> str:
        start = html.index(f'<section class="omnia-category" data-category="{key}"')
        return html[start : html.index("</section>", start)]

    def test_every_category_action_has_a_handler_on_the_dialog(self):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import HANDLERS, SettingsDialog

        for actions in CATEGORY_ACTIONS.values():
            for op, name, _style in actions:
                assert (
                    op in HANDLERS
                ), f"the {name} button sends {op!r} and nothing answers it"
                assert callable(getattr(SettingsDialog, HANDLERS[op], None))

    def test_every_keyed_category_is_one_a_plugin_declares(self):
        """Keyed by group NAME: a typo, or a group renamed on the plugin side, would drop the
        button from the page with nothing to say so."""
        import omnia.plugins  # noqa: F401  (runs every @register)
        from omnia.core.registry import get_registered

        groups = {cls.group for cls in get_registered().values()}

        assert set(CATEGORY_ACTIONS) <= groups, sorted(set(CATEGORY_ACTIONS) - groups)

    def test_the_ai_category_offers_the_ai_settings_window(self):
        assert [op for op, _n, _s in CATEGORY_ACTIONS["AI"]] == ["ai-settings"]

    def test_it_renders_in_its_category_header(self):
        ai = self._section(self._page(), "ai-1")
        head = ai[ai.index('<div class="omnia-cat-head">') : ai.index("omnia-cards")]

        assert 'data-action="ai-settings"' in head
        assert "omnia-cat-actions" in head
        assert "Settings" in head

    def test_it_renders_only_there(self):
        html = self._page()
        landing = html[html.index('id="omnia-landing"') :]
        landing = landing[: landing.index("</section>")]

        assert html.count('data-action="ai-settings"') == 1
        assert 'data-action="ai-settings"' not in landing
        assert 'data-action="ai-settings"' not in self._section(html, "reviewing-0")

    def test_a_category_without_actions_renders_no_container(self):
        assert "omnia-cat-actions" not in self._section(self._page(), "reviewing-0")

    def test_no_tile_contains_a_button(self):
        """A tile IS a <button>; a button inside it is invalid and splits the tile in two."""
        html = self._page()

        for tile in re.findall(
            r'<button type="button" class="omnia-tile.*?</button>', html, re.S
        ):
            assert "<button" not in tile[len("<button") :], tile

    def test_it_is_bound_by_the_same_handler_as_the_header_actions(self):
        # settings.js binds every [data-action] — so a button that wears it needs no JS of its
        # own, and one that did not would be inert.
        js = _page_js(self._page())

        assert 'querySelectorAll("[data-action]")' in js

    def test_pressing_it_opens_the_window_with_the_config(self, monkeypatch):
        import types

        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        import omnia.gui.ai_settings.dialog as ai_dialog
        from omnia.gui.settings.dialog import SettingsDialog

        opened: list = []
        monkeypatch.setattr(
            ai_dialog,
            "open_ai_settings",
            lambda repo, parent=None, **kw: opened.append((repo, parent)),
        )
        dialog = SettingsDialog.__new__(SettingsDialog)
        dialog._manager = types.SimpleNamespace(config="the-repo")
        dialog._shown_language = "en"

        # The root conftest's QTimer runs its closure inline, standing in for the next turn
        # of the event loop the real one defers to.
        assert dialog._on_ai_settings({}) is None
        assert opened == [("the-repo", dialog)]

    def test_a_language_switched_inside_it_redraws_this_page(self, monkeypatch):
        # A guide opened from its Per feature cards has an EN | VI of its own.
        import types

        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        import omnia.gui.ai_settings.dialog as ai_dialog
        from omnia.core import i18n
        from omnia.gui.settings.dialog import SettingsDialog

        monkeypatch.setattr(
            ai_dialog,
            "open_ai_settings",
            lambda repo, parent=None, **kw: i18n.set_language("vi"),
        )
        redraws: list = []
        dialog = SettingsDialog.__new__(SettingsDialog)
        dialog._manager = types.SimpleNamespace(config="the-repo")
        dialog._shown_language = "en"
        dialog._language_changed_elsewhere = lambda: redraws.append(i18n.language())

        dialog._on_ai_settings({})

        assert redraws == ["vi"]

    def test_the_header_row_is_unchanged(self):
        header = build_settings_html([], dark=False)
        header = header[: header.index('id="omnia-landing"')]

        assert 'data-action="sync"' in header
        assert 'data-action="ai-settings"' not in header


class TestTheSamplesButtonOpensTheLibrary:
    """The Sample Library has no card: the header's Samples button opens it (ADR-040)."""

    def test_it_sits_on_the_header_before_sync_and_no_tile_holds_it(self):
        html = build_settings_html([("Reviewing", [_card("auto_flip")])], dark=False)
        header = html[: html.index('id="omnia-landing"')]

        assert 'data-action="sample-library"' in header
        assert header.index('data-action="sample-library"') < header.index(
            'data-action="sync"'
        )

    def test_the_grid_has_no_samples_category_left(self):
        import omnia.plugins  # noqa: F401 - registers every plugin
        from omnia.core.manager import group_plugins
        from omnia.core.registry import FEATURE_REGISTRY

        groups = group_plugins([cls() for cls in FEATURE_REGISTRY.values()])
        assert "Samples & study" not in [name for name, _ in groups]

    def test_the_button_opens_the_librarys_own_window(self):
        import types

        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import SettingsDialog

        library = types.SimpleNamespace(id="sample_library")
        opened: list = []
        dialog = SettingsDialog.__new__(SettingsDialog)
        dialog._manager = types.SimpleNamespace(plugins=lambda: [library])
        dialog._open_custom_dialog = opened.append

        # The root conftest's QTimer runs its closure inline.
        assert dialog._on_sample_library({}) is None
        assert opened == [library]

    def test_without_the_library_nothing_opens(self):
        import types

        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import SettingsDialog

        opened: list = []
        dialog = SettingsDialog.__new__(SettingsDialog)
        dialog._manager = types.SimpleNamespace(plugins=lambda: [])
        dialog._open_custom_dialog = opened.append

        dialog._on_sample_library({})
        assert opened == []


class TestTheGradingCategoryOpensItsSettingsWindow:
    """Settings that are not features are tabs of their category's window (ADR-041)."""

    @staticmethod
    def _page(settings_categories=("Grading",)) -> str:
        return build_settings_html(
            [
                ("Reviewing", [_card("a")]),
                ("Grading", [_card("typed_accuracy")]),
                ("AI", [_card("smart_notes")]),
            ],
            dark=False,
            settings_categories=settings_categories,
        )

    @staticmethod
    def _section(html: str, key: str) -> str:
        start = html.index(f'<section class="omnia-category" data-category="{key}"')
        return html[start : html.index("</section>", start)]

    @staticmethod
    def _dialog(plugins):
        """A settings dialog over ``plugins``, without Qt."""
        import types

        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import SettingsDialog

        dialog = SettingsDialog.__new__(SettingsDialog)
        dialog._manager = types.SimpleNamespace(plugins=lambda: plugins)
        dialog.opened: list[str] = []
        dialog._open_category_settings = dialog.opened.append
        return dialog

    def test_the_button_is_the_category_settings_action(self):
        op, label, _style = CATEGORY_SETTINGS_ACTION

        assert op == "category-settings"
        assert (label, label.vi) == ("Settings", "Cài đặt")

    def test_it_renders_in_the_grading_header_and_nowhere_else(self):
        html = self._page()
        grading = self._section(html, "grading-1")
        head = grading[: grading.index("omnia-cards")]
        landing = html[html.index('id="omnia-landing"') :]
        landing = landing[: landing.index("</section>")]

        assert html.count('data-action="category-settings"') == 1
        assert 'data-action="category-settings" data-for="Grading"' in head
        assert 'data-action="category-settings"' not in landing
        for other in ("reviewing-0", "ai-2"):
            assert 'data-action="category-settings"' not in self._section(html, other)

    def test_a_category_without_settings_sections_has_none(self):
        assert 'data-action="category-settings"' not in self._page(())

    def test_it_reads_vietnamese_in_vietnamese(self):
        from omnia.core import i18n

        i18n.set_language("vi")

        head = self._section(self._page(), "grading-1")
        assert "Cài đặt" in head[: head.index("omnia-cards")]

    def test_it_is_wired_in_the_handlers_and_the_old_button_is_gone(self):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import HANDLERS, SettingsDialog

        assert HANDLERS["category-settings"] == "_on_category_settings"
        assert callable(getattr(SettingsDialog, "_on_category_settings", None))
        assert "grading-status" not in HANDLERS

    def test_pressing_it_opens_that_categorys_window(self):
        from omnia.plugins.display_interval import DisplayIntervalPlugin
        from omnia.plugins.grading_status import GradingStatusPlugin

        dialog = self._dialog([GradingStatusPlugin(), DisplayIntervalPlugin()])

        dialog._on_category_settings({"category": "Grading"})

        assert dialog.opened == ["Grading"]

    def test_a_category_with_no_sections_opens_nothing(self):
        from omnia.plugins.grading_status import GradingStatusPlugin

        dialog = self._dialog([GradingStatusPlugin()])

        dialog._on_category_settings({"category": "Reviewing"})

        assert dialog.opened == []

    def test_the_page_sends_the_category_with_the_op(self):
        js = _page_js(self._page())
        start = js.index('querySelectorAll("[data-action]")')
        handler = js[start : js.index("});\n  });", start)]

        assert 'getAttribute("data-for")' in handler
        # An action answered with a panel payload still has it drawn in place.
        assert "openConfig(payload, button)" in handler

    def test_the_grading_category_shows_and_counts_only_its_features(self):
        import omnia.plugins  # noqa: F401  (runs every @register)
        from omnia.core.manager import group_plugins
        from omnia.core.registry import get_registered
        from omnia.gui.settings.categories import category_order

        features = [cls() for cls in get_registered().values()]
        grouped = group_plugins(features, order=category_order())
        real = sorted(
            p.id for p in features if p.group == "Grading" and not p.always_on
        )
        html = build_settings_html(
            [(name, [_card(p.id) for p in members]) for name, members in grouped],
            dark=False,
        )
        key = category_key("Grading", [name for name, _ in grouped])
        shown = re.findall(
            r'class="omnia-card[^"]*" data-id="([^"]+)"', self._section(html, key)
        )
        total = re.search(rf'data-category="{key}" data-total="(\d+)"', html)

        assert "grading_status" not in shown
        assert "display_interval" not in shown
        assert sorted(shown) == real and real
        assert total and int(total.group(1)) == len(real)


class TestTheConfigPanelIsReachable:
    """The panel is a third view of this page, so the page has to carry it and wire it."""

    @staticmethod
    def _page() -> str:
        return build_settings_html(
            [("Reviewing", [_card("a")]), ("AI", [_card("b")])], dark=False
        )

    def test_the_panel_ships_in_the_document(self):
        # Built once in the markup and filled by JS, so a new plugin needs no markup of its own.
        html = self._page()

        for handle in (
            'id="omnia-config"',
            'id="omnia-config-fields"',
            'id="omnia-config-name"',
            "omnia-config-save",
            "omnia-config-cancel",
            "omnia-config-back",
        ):
            assert handle in html, handle

    def test_the_js_renders_every_control_the_payload_can_ask_for(self):
        # Python decides which control a field gets; a name it can produce and this page cannot
        # draw is a settings row that silently is not there.
        from omnia.gui.settings.config_panel import CONTROLS

        js = _page_js(self._page())
        for control in CONTROLS:
            assert f"{control}:" in js or f'"{control}"' in js, control

    def test_both_numeric_controls_clamp_what_they_read(self):
        """A control whose bounds are only advisory writes a value the settings model refuses.

        `min`/`max` on an `<input>` drive `:invalid` STYLING; `.value` still returns whatever
        was typed. `sliderControl` clamped from the start and `numberControl` did not, and the
        widest-bounded fields (`word_lookup.port`, `overdue_guard.force_again_after_days`) are
        exactly the ones the slider-step rule sends to the number box. Python refuses such a
        save now, but a control that cannot produce the value is the half that keeps the panel
        from arguing with the person using it.
        """
        js = _page_js(self._page())

        for control in ("sliderControl", "numberControl"):
            start = js.index("function " + control)
            body = js[start : js.index("\n  function ", start + 1)]
            assert "Math.max" in body and "Math.min" in body, (
                control + " reads its input without clamping it to the field's bounds"
            )

    def test_the_save_op_has_a_handler(self):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import HANDLERS, SettingsDialog

        assert "save-config" in HANDLERS
        assert callable(getattr(SettingsDialog, HANDLERS["save-config"], None))

    def test_the_page_sends_exactly_the_ops_the_dialog_answers(self):
        # Both directions. An op the page sends that nothing answers is an inert control;
        # a handler nothing sends is dead weight that reads as a feature.
        import re

        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.settings.dialog import HANDLERS

        js = _page_js(self._page())
        sent = set(re.findall(r'send\(\s*"([a-z-]+)"', js))
        # `send(button.getAttribute("data-action"), …)` covers the header actions, which are
        # checked against HANDLERS by TestEveryTileIsWiredToSomething.
        assert sent, "no literal op found in the page JS"
        assert sent <= set(HANDLERS), sorted(sent - set(HANDLERS))

    def test_the_panel_back_is_not_swept_up_by_the_landing_handler(self):
        # It wears .omnia-back for the same look but must return to the CATEGORY. Binding the
        # generic handler to it would send the reader to the landing instead, losing their place.
        js = _page_js(self._page())

        assert ".omnia-back:not(.omnia-config-back)" in js


class TestTheCategoryHandleMatchesTheMarkup:
    """The handle carries a POSITION, so it has to come from what was actually rendered."""

    def test_it_matches_the_rendered_section(self):
        import re

        groups = [("Reviewing", [_card("a")]), ("AI", [_card("b")])]
        html = build_settings_html(groups, dark=False)
        rendered = [name for name, _ in groups]

        for name in rendered:
            key = category_key(name, rendered)
            assert f'data-category="{key}"' in html, (name, key)
        # And nothing else claims to be a category.
        assert set(
            re.findall(r'class="omnia-category" data-category="([^"]+)"', html)
        ) == {category_key(name, rendered) for name in rendered}

    def test_a_group_with_no_plugins_shifts_the_ones_after_it(self):
        # `group_plugins` drops an empty group, so the configured order and the rendered one are
        # different lists. Deriving the handle from the configured order would point Back at a
        # category that is not on the page — on exactly the installs where a feature is absent.
        full = ["Reviewing", "Grading", "AI"]
        without_grading = ["Reviewing", "AI"]

        assert category_key("AI", full) != category_key("AI", without_grading)
        assert category_key("AI", without_grading).endswith("-1")

    def test_an_unrendered_group_does_not_raise(self):
        # Nothing can open its panel anyway — it has no card to press.
        assert category_key("Nowhere", ["Reviewing"]) == "nowhere-1"


_DOM_STUB = """
// A DOM thin enough to build the control and press it. Elements are real objects so `style`,
// `title` and attributes can be read back, `appendChild` records the tree, and listeners are
// kept so a press can be dispatched at one.
const NODES = [];
function make(tag, cls, text) {
  const node = {
    tag: tag || "", className: cls || "", textContent: text == null ? "" : String(text),
    style: {setProperty() {}}, attrs: {}, children: [], _on: {}, hidden: false, title: "",
    // No layout here: 0 wide with nothing overflowing, until a test says otherwise.
    scrollWidth: 0, clientWidth: 0,
    classList: {toggle() {}, add() {}},
    appendChild(child) { this.children.push(child); return child; },
    addEventListener(name, cb) { this._on[name] = cb; },
    setAttribute(name, value) { this.attrs[name] = value; },
    // 100px over the field's 0..1 scale, so a clientX IS the value in percent.
    getBoundingClientRect: () => ({left: 0, width: 100}),
  };
  NODES.push(node);
  return node;
}
const el = (tag, cls, text) => make(tag, cls, text);
const document = {createElement: (tag) => make(tag), createTextNode: (t) => make("#text", "", t)};
const WINDOW_ON = {};
const window = {
  addEventListener(name, cb) { WINDOW_ON[name] = cb; },
  removeEventListener(name) { delete WINDOW_ON[name]; },
};
// Resize observers register here, so a test can fire "the track was laid out / resized".
const RESIZE = [];
class ResizeObserver {
  constructor(cb) { RESIZE.push(cb); }
  observe() {}
}
/** Every bit of text under `node`, in order. */
function textOf(node) {
  return (node.textContent || "") + node.children.map(textOf).join("");
}
"""


def _extract(*names: str) -> str:
    """Pull whole functions out of the page script by name, as source.

    Running the shipped source is the point: a harness that reimplemented the control would
    have passed while the control itself was broken, which is what happened the first time.
    """
    import re

    import omnia.gui.assets as assets
    import omnia.gui.settings.html as settings_html
    from omnia.gui.assets import read_asset, read_assets

    source = read_assets(
        settings_html.__file__, "web", names=settings_html._PAGE_JS_PARTS
    )
    # The page's `t()` comes from web/i18n.js, which every page builder prepends (with_i18n).
    out = [read_asset(assets.__file__, "web", "i18n.js")]
    for name in names:
        found = re.search(r"  function " + name + r"\(.*?\n  \}", source, re.S)
        assert found, f"{name} moved"
        out.append(found.group(0).replace("  function ", "function ", 1))
    return "\n".join(out)


def _run_js(script: str) -> dict:
    import json
    import subprocess

    result = subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def _banded_fields(**overrides):
    """A hand-built track: two cutoffs on 0..1 and three toggled bands, plus a bystander.

    Keyword overrides replace a field by key, which is how each fallback reason is staged.
    """
    spec = Bands(
        title="Track",
        cutoffs=("low", "mid"),
        bands=(
            Band("a", "A", "on_a", tone="danger"),
            Band("b", "B", "on_b"),
            Band("c", "C", "on_c"),
        ),
        top_closed=0.0,
    )
    fields = {
        "low": ConfigField("low", "Low", "float", 0.2, "low help", (), 0.0, 1.0),
        "mid": ConfigField(
            "mid", "Mid", "float", 0.5, "mid help", (), 0.0, 1.0, bands=spec
        ),
        "a": ConfigField("a", "A band", "choice", "on_a", "a help", ("on_a", "no")),
        "b": ConfigField("b", "B band", "choice", "on_b", "b help", ("on_b", "no")),
        "c": ConfigField("c", "C band", "choice", "on_c", "c help", ("on_c", "no")),
        "other": ConfigField("other", "Other", "bool", True),
    }
    fields.update(overrides)
    return [field for field in fields.values() if field is not None]


class TestBandsPayload:
    """Python decides whether a declared track can be drawn, and what it carries."""

    def _payloads(self, fields, values=None):
        from omnia.gui.settings.config_panel import _field_payloads

        return _field_payloads(fields, values or {})

    def test_the_track_is_one_row_carrying_every_member(self):
        rows = self._payloads(
            _banded_fields(), {"low": 0.3, "mid": 0.6, "b": "no", "c": "sideways"}
        )
        track = rows[0]

        assert [row["key"] for row in rows] == ["mid", "other"]
        assert (track["control"], track["label"], track["value"]) == (
            "bands",
            "Track",
            0.6,
        )
        assert (track["min"], track["max"], track["step"]) == (0.0, 1.0, 0.05)
        assert (track["offLabel"], track["topClosedValue"]) == ("No", 0.0)
        assert track["cutoffs"] == [
            {"key": "low", "label": "Low", "help": "low help", "value": 0.3},
            {"key": "mid", "label": "Mid", "help": "mid help", "value": 0.6},
        ]
        assert [
            (b["key"], b["label"], b["on"], b["off"], b["value"])
            for b in track["bands"]
        ] == [
            ("a", "A", "on_a", "no", "on_a"),
            ("b", "B", "on_b", "no", "no"),
            # Neither on nor off: passed through, so looking cannot rewrite it.
            ("c", "C", "on_c", "no", "sideways"),
        ]
        assert [b["tone"] for b in track["bands"]] == ["danger", "", ""]
        assert track["bands"][0]["help"] == "a help"

    def test_it_serialises(self):
        json.dumps(self._payloads(_banded_fields()))

    @pytest.mark.parametrize(
        "broken",
        [
            pytest.param({"low": None}, id="a cutoff is missing"),
            pytest.param(
                {"low": ConfigField("low", "Low", "float", 0.2, "", (), 0.0, 2.0)},
                id="a cutoff is on another scale",
            ),
            pytest.param(
                {"low": ConfigField("low", "Low", "text", "x")},
                id="a cutoff is not a number",
            ),
            pytest.param({"b": None}, id="a toggle is missing"),
            pytest.param(
                {"b": ConfigField("b", "B", "text", "on_b")},
                id="a toggle is not a choice",
            ),
            pytest.param(
                {"b": ConfigField("b", "B", "choice", "on_b", "", ("on_b",))},
                id="a toggle cannot store off",
            ),
        ],
    )
    def test_a_declaration_that_does_not_resolve_gives_every_field_a_row(self, broken):
        fields = _banded_fields(**broken)
        rows = self._payloads(fields)

        assert [row["key"] for row in rows] == [field.key for field in fields]
        assert "bands" not in {row["control"] for row in rows}

    def test_a_lead_that_is_not_one_of_its_cutoffs_is_not_a_track(self):
        import dataclasses

        fields = _banded_fields()
        spec = fields[1].bands
        fields[1] = dataclasses.replace(
            fields[1], bands=dataclasses.replace(spec, cutoffs=("low", "other"))
        )

        assert len(self._payloads(fields)) == len(fields)

    def test_a_lead_that_would_not_be_a_slider_is_not_a_track(self):
        import dataclasses

        fields = _banded_fields()
        fields[1] = dataclasses.replace(fields[1], maximum=None)
        rows = self._payloads(fields)

        assert len(rows) == len(fields)
        assert rows[1]["control"] == "number"

    @pytest.mark.parametrize(
        ("kwargs", "message"),
        [
            (dict(cutoffs=(), bands=(("a",),)), "at least one cutoff"),
            (dict(cutoffs=("x",), bands=(("a",),)), "needs 2 bands"),
            (dict(cutoffs=("x",), bands=(("a",), ("x",))), "twice"),
        ],
    )
    def test_a_malformed_declaration_is_refused_where_it_is_written(
        self, kwargs, message
    ):
        bands = tuple(Band(key, key, key) for (key,) in kwargs["bands"])
        with pytest.raises(ValueError, match=message):
            Bands(title="t", cutoffs=kwargs["cutoffs"], bands=bands)


#: The values the settings track was designed against: Again below 0.4, pass at 0.9, Easy only
#: for a perfect answer.
_LIVE = {"again_threshold": 0.4, "threshold": 0.9, "high_threshold": 1.0}


def _typed_accuracy_rows(values):
    from omnia.core.config.schema import schema_from_model
    from omnia.gui.settings.config_panel import _field_payloads
    from omnia.plugins.typed_accuracy.config import TypedAccuracySettings

    return _field_payloads(schema_from_model(TypedAccuracySettings), values)


class TestTypedAccuracyDrawsOneBandsTrack:
    """End to end from the real settings model: the declaration is the load-bearing half."""

    def test_seven_settings_one_row(self):
        rows = _typed_accuracy_rows(_LIVE)
        track = rows[0]

        assert [row["key"] for row in rows] == ["threshold", "show_stats"]
        assert track["control"] == "bands"
        assert [c["key"] for c in track["cutoffs"]] == [
            "again_threshold",
            "threshold",
            "high_threshold",
        ]
        assert [b["key"] for b in track["bands"]] == [
            "again_ease",
            "fail_ease",
            "pass_ease",
            "high_ease",
        ]
        assert [b["label"] for b in track["bands"]] == ["Again", "Hard", "Good", "Easy"]
        assert [b["tone"] for b in track["bands"]] == [
            "danger",
            "warning",
            "success",
            "info",
        ]

    def test_the_stored_values_reach_the_payload(self):
        track = _typed_accuracy_rows({**_LIVE, "pass_ease": "no"})[0]

        assert [c["value"] for c in track["cutoffs"]] == [0.4, 0.9, 1.0]
        assert [b["value"] for b in track["bands"]] == ["again", "hard", "no", "easy"]


_NEEDS_NODE = pytest.mark.skipif(
    shutil.which("node") is None,
    reason="needs a JS engine; CI runners all ship node, a contributor's box may not",
)


def _drive(values, steps=(), closable=True):
    """Open the shipped `bandsControl` on Typing Accuracy's real payload and apply `steps`.

    The payload is built by Python from the real model, so a test cannot pass against a shape
    the page never receives. Steps, applied in order through the control's OWN listeners:

    * ``["drag", i, down_x, [move_x, ...]]`` — press handle ``i``, move, release. The stub
      track is 100px over the 0..1 scale, so x is the value in percent;
    * ``["key", i, key]`` — a keydown on handle ``i``;
    * ``["type", i, text]`` / ``["bad", i]`` — text in box ``i``, or text the browser cannot
      parse yet (``validity.badInput``);
    * ``["blur", i]`` — leave box ``i``;
    * ``["click", j]`` / ``["chip", j]`` — click band ``j``'s segment, or its chip;
    * ``["overflow", j]`` — make segment ``j``'s label wider than the segment, then fire the
      track's resize observer, as a real layout would.

    ``closable=False`` clears ``topClosedValue``, giving a track whose top band cannot close.

    Returns what Save would write (``values``), plus each handle, box and segment as drawn.
    """
    (track,) = [r for r in _typed_accuracy_rows(values) if r["control"] == "bands"]
    if not closable:
        track["topClosedValue"] = None
    script = _DOM_STUB + _extract("bandsControl") + f"""
const field = {json.dumps(track)};
const built = bandsControl(field);
const handles = NODES.filter((n) => n.attrs.role === "slider");
const boxes = NODES.filter((n) => n.tag === "input" && n.type === "number");
const segs = NODES.filter((n) => n.className === "omnia-bands-seg");
const chips = NODES.filter((n) => n.className === "omnia-bands-chip");
const ev = (x) => ({{clientX: x, key: "", preventDefault() {{}}, stopPropagation() {{}}}});
for (const step of {json.dumps(list(steps))}) {{
  const [kind, i] = step;
  if (kind === "drag") {{
    handles[i]._on.mousedown(ev(step[2]));
    step[3].forEach((x) => WINDOW_ON.mousemove && WINDOW_ON.mousemove(ev(x)));
    WINDOW_ON.mouseup && WINDOW_ON.mouseup();
  }} else if (kind === "key") {{
    handles[i]._on.keydown(Object.assign(ev(0), {{key: step[2]}}));
  }} else if (kind === "type" || kind === "bad") {{
    boxes[i].validity = {{badInput: kind === "bad"}};
    boxes[i].value = kind === "bad" ? "" : step[2];
    boxes[i]._on.input();
  }} else if (kind === "blur") {{
    boxes[i]._on.blur();
  }} else if (kind === "click") {{
    segs[i]._on.click();
  }} else if (kind === "chip") {{
    chips[i]._on.click();
  }} else if (kind === "overflow") {{
    segs[i].scrollWidth = 40;
    segs[i].clientWidth = 20;
    RESIZE.forEach((cb) => cb());
  }}
}}
const readers = Object.assign({{[field.key]: built.read}}, built.extra);
const values = {{}};
Object.keys(readers).forEach((k) => {{ values[k] = readers[k](); }});
console.log(JSON.stringify({{
  values: values,
  handles: handles.map((h) => ({{left: h.style.left, text: h.attrs["aria-valuetext"],
                                  label: h.attrs["aria-label"]}})),
  boxes: boxes.map((b) => ({{value: b.value, placeholder: b.placeholder || ""}})),
  segs: segs.map((s) => ({{text: textOf(s), hidden: s.hidden, type: s.type,
                           pressed: s.attrs["aria-pressed"], label: s.attrs["aria-label"],
                           left: s.style.left, width: s.style.width,
                           tone: s.attrs["data-tone"] || "", fit: s.attrs["data-fit"]}})),
  chips: chips.map((c) => ({{name: textOf(c.children[0]), range: textOf(c.children[1]),
                             hidden: c.hidden, type: c.type, pressed: c.attrs["aria-pressed"],
                             label: c.attrs["aria-label"], tone: c.attrs["data-tone"] || ""}})),
}}));
"""
    return _run_js(script)


def _cutoffs(read):
    v = read["values"]
    return (v["again_threshold"], v["threshold"], v["high_threshold"])


@_NEEDS_NODE
class TestLookingAtTheTrackChangesNothing:
    """Opening the panel and pressing Save to change something else must write what is stored.

    Snapping on load would move an off-grid cutoff the moment the panel opened; a reader that
    re-derived a value would rewrite it. Both happened to the control this replaces.
    """

    @pytest.mark.parametrize(
        "cutoffs",
        [
            pytest.param((0.4, 0.9, 1.0), id="the live profile"),
            pytest.param((0.42, 0.72, 0.93), id="off the step grid"),
            pytest.param((0.0, 0.7, 0.0), id="the shipped defaults"),
        ],
    )
    def test_every_stored_value_reads_back_exactly(self, cutoffs):
        stored = dict(
            zip(
                ("again_threshold", "threshold", "high_threshold"), cutoffs, strict=True
            )
        )
        read = _drive(stored)

        assert _cutoffs(read) == cutoffs
        assert [read["values"][k] for k in ("again_ease", "fail_ease")] == [
            "again",
            "hard",
        ]
        assert [read["values"][k] for k in ("pass_ease", "high_ease")] == [
            "good",
            "easy",
        ]

    def test_an_unknown_toggle_value_is_read_back_verbatim(self):
        read = _drive({**_LIVE, "fail_ease": "sideways"})

        assert read["values"]["fail_ease"] == "sideways"
        assert read["segs"][1]["text"] == "Hard"  # graded as Hard, so drawn as on

    def test_the_boxes_open_on_the_stored_values(self):
        read = _drive({"again_threshold": 0.42, "threshold": 0.72})

        assert [b["value"] for b in read["boxes"]] == ["0.42", "0.72", ""]
        assert read["boxes"][2]["placeholder"] == "off"


@_NEEDS_NODE
class TestOutOfOrderCutoffsAreShownAsTheyGrade:
    """A synced set can be out of order. It is drawn, and saved, as the grading it produces."""

    def test_an_again_mark_above_the_pass_mark_reads_as_the_pass_mark(self):
        read = _drive({"again_threshold": 0.9, "threshold": 0.7})

        assert _cutoffs(read) == (0.7, 0.7, 0.0)

    def test_an_easy_mark_below_the_pass_mark_reads_as_no_easy_band(self):
        read = _drive({"threshold": 0.7, "high_threshold": 0.5})

        assert read["values"]["high_threshold"] == 0.0
        assert read["handles"][2]["text"] == "off"


@_NEEDS_NODE
class TestDraggingAHandle:
    def test_a_handle_moves_on_the_step_grid(self):
        read = _drive(_LIVE, [["drag", 1, 90, [81]]])

        assert _cutoffs(read) == (0.4, 0.8, 1.0)

    def test_handles_never_cross_and_never_push(self):
        read = _drive(
            {"again_threshold": 0.4, "threshold": 0.7, "high_threshold": 0.9},
            [["drag", 1, 70, [99]], ["drag", 0, 40, [100]]],
        )

        assert _cutoffs(read) == (0.9, 0.9, 0.9)

    def test_dragging_the_top_handle_past_the_end_closes_its_band(self):
        read = _drive(
            {"threshold": 0.7, "high_threshold": 0.9}, [["drag", 2, 90, [110]]]
        )

        assert read["values"]["high_threshold"] == 0.0
        assert read["handles"][2]["text"] == "off"
        assert read["segs"][3]["hidden"] is True
        assert read["segs"][2]["hidden"] is False

    @pytest.mark.parametrize("release_at", [100, 98])
    def test_a_release_at_the_end_keeps_easy_for_a_perfect_answer(self, release_at):
        """At the end is 1.0, not closed: closing on the snapped value made a stored 1.0
        unreachable by mouse, and turned it into "no Easy band" the moment it was nudged.
        """
        read = _drive(
            {"threshold": 0.7, "high_threshold": 0.9}, [["drag", 2, 90, [release_at]]]
        )

        assert read["values"]["high_threshold"] == 1.0
        assert read["handles"][2]["text"] == "1"
        assert read["segs"][3]["hidden"] is False

    def test_touching_a_perfect_only_handle_does_not_close_it(self):
        read = _drive(_LIVE, [["drag", 2, 100, [100.5, 99.6]]])

        assert read["values"]["high_threshold"] == 1.0

    def test_a_parked_handle_dragged_back_in_reopens_at_the_pointer(self):
        read = _drive({"threshold": 0.7}, [["drag", 2, 115, [114, 85]]])

        assert read["values"]["high_threshold"] == 0.85
        assert read["segs"][3]["hidden"] is False

    def test_a_press_without_movement_changes_nothing(self):
        read = _drive({"threshold": 0.72}, [["drag", 1, 72, []]])

        assert read["values"]["threshold"] == 0.72


@_NEEDS_NODE
class TestHandlesThatShareAPositionAreChosenByDirection:
    """Paint order must never decide which of two coinciding handles a press moves.

    Under the control this replaces, the later-painted handle took every shared press, so the
    one visible mark could not be moved and an unseen one switched a band on (#109).
    """

    def _shared(self, steps):
        return _drive(
            {"again_threshold": 0.7, "threshold": 0.7, "high_threshold": 0.0}, steps
        )

    @pytest.mark.parametrize("pressed", [0, 1])
    def test_moving_right_takes_the_higher_one(self, pressed):
        read = self._shared([["drag", pressed, 70, [70.4, 80]]])

        assert _cutoffs(read)[:2] == (0.7, 0.8)

    @pytest.mark.parametrize("pressed", [0, 1])
    def test_moving_left_takes_the_lower_one(self, pressed):
        read = self._shared([["drag", pressed, 70, [60]]])

        assert _cutoffs(read)[:2] == (0.6, 0.7)

    def test_an_open_top_band_at_the_pass_mark_separates_the_same_way(self):
        stored = {"threshold": 0.8, "high_threshold": 0.8}

        assert _cutoffs(_drive(stored, [["drag", 1, 80, [90]]]))[1:] == (0.8, 0.9)
        assert _cutoffs(_drive(stored, [["drag", 2, 80, [70]]]))[1:] == (0.7, 0.8)


@_NEEDS_NODE
class TestTheKeyboardReachesEveryState:
    def test_a_step_right_from_the_end_closes_and_a_step_left_reopens(self):
        stored = {"threshold": 0.7, "high_threshold": 0.95}

        one = _drive(stored, [["key", 2, "ArrowRight"]])
        two = _drive(stored, [["key", 2, "ArrowRight"], ["key", 2, "ArrowRight"]])
        back = _drive(
            stored, [["key", 2, "ArrowRight"]] * 2 + [["key", 2, "ArrowLeft"]]
        )

        assert one["values"]["high_threshold"] == 1.0  # a perfect answer only
        assert two["values"]["high_threshold"] == 0.0  # no Easy band
        assert back["values"]["high_threshold"] == 1.0

    def test_end_closes_the_top_band_and_home_goes_to_the_neighbour(self):
        stored = {"again_threshold": 0.4, "threshold": 0.7, "high_threshold": 0.95}

        assert _drive(stored, [["key", 2, "End"]])["values"]["high_threshold"] == 0.0
        assert _drive(stored, [["key", 2, "Home"]])["values"]["high_threshold"] == 0.7
        assert _drive(stored, [["key", 1, "Home"]])["values"]["threshold"] == 0.4
        assert _drive(stored, [["key", 1, "End"]])["values"]["threshold"] == 0.95

    def test_home_on_a_closed_top_handle_reopens_it_at_the_end(self):
        # Like a step left from closed: the handle is parked past the end, so the nearest open
        # state is the end itself, not the pass mark at the far side of the Good band.
        read = _drive({"threshold": 0.7}, [["key", 2, "Home"]])

        assert read["values"]["high_threshold"] == 1.0

    def test_page_keys_move_ten_steps_within_the_neighbours(self):
        read = _drive(_LIVE, [["key", 1, "PageDown"]])

        assert read["values"]["threshold"] == 0.4


@_NEEDS_NODE
class TestAParticularValueCanBeTyped:
    def test_a_value_off_the_step_grid_is_kept_exactly(self):
        read = _drive(_LIVE, [["type", 1, "0.72"]])

        assert read["values"]["threshold"] == 0.72

    def test_clearing_the_top_box_closes_the_band(self):
        read = _drive(_LIVE, [["type", 2, ""]])

        assert read["values"]["high_threshold"] == 0.0

    def test_typing_one_keeps_easy_for_a_perfect_answer(self):
        # Not closed: "1" is a mark a perfect answer reaches; closing is a different setting.
        read = _drive({"threshold": 0.7}, [["type", 2, "1"]])

        assert read["values"]["high_threshold"] == 1.0
        assert read["segs"][3]["hidden"] is False

    def test_text_that_is_not_a_number_yet_moves_nothing(self):
        read = _drive(_LIVE, [["bad", 2], ["bad", 1]])

        assert _cutoffs(read) == (0.4, 0.9, 1.0)

    def test_a_typed_value_is_clamped_between_the_neighbours(self):
        read = _drive(_LIVE, [["type", 0, "0.95"], ["type", 2, "1.5"]])

        assert _cutoffs(read) == (0.9, 0.9, 1.0)

    def test_typing_zero_in_the_easy_box_closes_the_band(self):
        # The help says 0 means "no Easy band"; clamping it up to the pass mark instead made
        # every pass Easy.
        read = _drive(_LIVE, [["type", 2, "0"]])

        assert read["values"]["high_threshold"] == 0.0
        assert read["segs"][3]["hidden"] is True

    def test_typing_below_the_pass_mark_in_the_easy_box_closes_the_band(self):
        # The same rule as on load: a stored Easy mark under the pass mark reads as closed.
        read = _drive(_LIVE, [["type", 2, "0.5"]])

        assert read["values"]["high_threshold"] == 0.0

    def test_typing_the_pass_mark_in_the_easy_box_makes_every_pass_easy(self):
        read = _drive(_LIVE, [["type", 2, "0.9"]])

        assert read["values"]["high_threshold"] == 0.9
        assert read["segs"][3]["hidden"] is False

    def test_a_zero_on_the_way_to_a_value_does_not_stick(self):
        read = _drive(_LIVE, [["type", 2, "0"], ["type", 2, "0.95"]])

        assert read["values"]["high_threshold"] == 0.95

    def test_the_box_being_typed_into_is_not_rewritten_under_the_cursor(self):
        read = _drive(_LIVE, [["type", 2, "0"]])

        assert read["boxes"][2]["value"] == "0"

    def test_leaving_the_box_tidies_it(self):
        closed = _drive(_LIVE, [["type", 2, "0"], ["blur", 2]])
        clamped = _drive(_LIVE, [["type", 0, "0.95"], ["blur", 0]])

        assert closed["boxes"][2]["value"] == ""
        assert clamped["boxes"][0]["value"] == "0.9"


@_NEEDS_NODE
class TestEachBandIsASwitch:
    def test_a_click_switches_a_band_to_no_and_back(self):
        once = _drive(_LIVE, [["click", 1]])
        twice = _drive(_LIVE, [["click", 1], ["click", 1]])

        assert once["values"]["fail_ease"] == "no"
        assert (once["segs"][1]["text"], once["segs"][1]["pressed"]) == ("No", "false")
        assert once["segs"][1]["label"] == "Hard band: No"
        assert twice["values"]["fail_ease"] == "hard"
        assert (twice["segs"][1]["text"], twice["segs"][1]["pressed"]) == (
            "Hard",
            "true",
        )

    def test_every_band_is_a_real_button(self):
        segs = _drive(_LIVE)["segs"]

        assert len(segs) == 4
        assert {s["type"] for s in segs} == {"button"}

    def test_an_unknown_value_becomes_no_on_the_first_click(self):
        read = _drive({**_LIVE, "fail_ease": "sideways"}, [["click", 1]])

        assert read["values"]["fail_ease"] == "no"


@_NEEDS_NODE
class TestWhatTheTrackShows:
    def test_a_band_with_no_width_is_hidden(self):
        defaults = _drive({})  # no Again band, no Easy band
        every_pass_easy = _drive({"threshold": 0.8, "high_threshold": 0.8})

        assert [s["hidden"] for s in defaults["segs"]] == [True, False, False, True]
        assert every_pass_easy["segs"][2]["hidden"] is True
        assert every_pass_easy["segs"][3]["hidden"] is False

    def test_handles_are_never_drawn_out_of_order(self):
        """Capping only the top handle drew Easy at 1.0 LEFT of a pass mark at 0.95 on a narrow
        track. Every handle of a closable track carries the same cap, which keeps their order.
        """
        read = _drive({"threshold": 0.95, "high_threshold": 1.0})
        cap = "calc(100% - var(--omnia-bands-sliver)))"
        lefts = [h["left"] for h in read["handles"]]

        assert all(left.startswith("min(") and left.endswith(cap) for left in lefts)
        percents = [float(left[4 : left.index("%")]) for left in lefts]
        assert percents == sorted(percents)

    def test_easy_for_a_perfect_answer_still_has_a_sliver_to_click(self):
        read = _drive(_LIVE)

        assert read["segs"][3]["hidden"] is False
        assert "calc(100% - var(--omnia-bands-sliver))" in read["segs"][3]["left"]
        assert "calc(100% - var(--omnia-bands-sliver))" in read["handles"][2]["left"]
        # The band below ends where the sliver starts.
        assert "calc(100% - var(--omnia-bands-sliver))" in read["segs"][2]["width"]

    def test_a_closed_top_handle_announces_off(self):
        read = _drive({"threshold": 0.7})

        assert read["handles"][2]["text"] == "off"
        assert read["handles"][2]["left"] == ""  # parked by the stylesheet, not placed

    def test_each_handle_is_named_after_its_cutoff(self):
        labels = [h["label"] for h in _drive(_LIVE)["handles"]]

        assert labels == ["Again below", "Pass mark", "Easy from"]


@_NEEDS_NODE
class TestEveryOpenBandHasAChip:
    """A narrow band has no room for its label ("Goo", "asy"); its chip names it in full."""

    def test_one_chip_per_band_with_its_name_and_range(self):
        chips = _drive(_LIVE)["chips"]

        assert [(c["name"], c["range"]) for c in chips] == [
            ("Again", "0.0\u20130.4"),
            ("Hard", "0.4\u20130.9"),
            ("Good", "0.9\u20131.0"),
            ("Easy", "1.0"),  # perfect answers only
        ]
        assert {c["type"] for c in chips} == {"button"}
        assert chips[1]["label"] == "Hard band, 0.4\u20130.9: Hard"

    def test_a_chip_toggles_exactly_like_its_segment(self):
        by_chip = _drive(_LIVE, [["chip", 2]])
        by_segment = _drive(_LIVE, [["click", 2]])

        assert by_chip["values"] == by_segment["values"]
        assert by_chip["values"]["pass_ease"] == "no"
        for read in (by_chip, by_segment):
            assert (read["chips"][2]["name"], read["chips"][2]["pressed"]) == (
                "No",
                "false",
            )
            assert (read["segs"][2]["text"], read["segs"][2]["pressed"]) == (
                "No",
                "false",
            )

    def test_a_chip_and_a_segment_share_one_toggle(self):
        read = _drive(_LIVE, [["chip", 1], ["click", 1]])

        assert read["values"]["fail_ease"] == "hard"
        assert read["chips"][1]["pressed"] == "true"

    def test_a_closed_or_empty_band_hides_its_chip_like_its_segment(self):
        defaults = _drive({})  # no Again band, no Easy band

        assert [c["hidden"] for c in defaults["chips"]] == [True, False, False, True]
        assert [c["hidden"] for c in defaults["chips"]] == [
            s["hidden"] for s in defaults["segs"]
        ]

    def test_a_label_that_does_not_fit_is_hidden_in_the_segment_only(self):
        read = _drive(_LIVE, [["overflow", 2]])

        assert read["segs"][2]["fit"] == "false"
        assert read["segs"][1]["fit"] == "true"
        assert read["chips"][2]["name"] == "Good"
        # Still named for a screen reader, and still a target.
        assert read["segs"][2]["label"] == "Good band: Good"

    def test_the_fit_is_measured_again_when_the_bands_move(self):
        read = _drive(_LIVE, [["overflow", 2], ["drag", 1, 90, [50]]])

        assert (
            read["segs"][2]["fit"] == "false"
        )  # re-measured on paint, still too narrow


@_NEEDS_NODE
class TestEachBandWearsItsTone:
    def test_segments_and_chips_carry_the_declared_tone(self):
        read = _drive(_LIVE)
        tones = ["danger", "warning", "success", "info"]

        assert [s["tone"] for s in read["segs"]] == tones
        assert [c["tone"] for c in read["chips"]] == tones

    def test_the_stylesheet_colours_every_tone_in_both_themes(self):
        css = _page_css(build_settings_html([], dark=False))

        for tone in ("danger", "warning", "success", "info"):
            assert f'.omnia-bands-seg[data-tone="{tone}"]' in css
            assert f"--tone-{tone}:" in css
        assert re.search(r'\.omnia-bands-seg\[aria-pressed="false"\]::before\s*\{', css)
        for banned in ("color-mix", ":has(", "@container", "@property"):
            assert banned not in css, banned


@_NEEDS_NODE
class TestATrackWhoseTopBandCannotClose:
    """``top_closed=None``: the top cutoff is an ordinary handle with no parked state."""

    _STORED = {"again_threshold": 0.4, "threshold": 0.7, "high_threshold": 0.95}

    def test_dragging_past_the_end_stops_at_the_end(self):
        read = _drive(self._STORED, [["drag", 2, 95, [120]]], closable=False)

        assert read["values"]["high_threshold"] == 1.0
        assert read["handles"][2]["text"] == "1"

    def test_end_and_a_step_past_it_stay_at_the_end(self):
        read = _drive(
            self._STORED,
            [["key", 2, "End"], ["key", 2, "ArrowRight"]],
            closable=False,
        )

        assert read["values"]["high_threshold"] == 1.0

    def test_typing_zero_clamps_rather_than_closing(self):
        read = _drive(self._STORED, [["type", 2, "0"], ["blur", 2]], closable=False)

        assert read["values"]["high_threshold"] == 0.7
        assert read["boxes"][2]["value"] == "0.7"

    def test_clearing_its_box_is_mid_edit_and_its_box_has_no_off_placeholder(self):
        read = _drive(self._STORED, [["type", 2, ""]], closable=False)

        assert read["values"]["high_threshold"] == 0.95
        assert read["boxes"][2]["placeholder"] == ""

    def test_no_handle_carries_the_sliver_cap(self):
        lefts = [h["left"] for h in _drive(self._STORED, closable=False)["handles"]]

        assert lefts == ["40%", "70%", "95%"]


class TestTheBandsControlIsWiredIn:
    def _js(self) -> str:
        import omnia.gui.settings.html as settings_html
        from omnia.gui.assets import read_assets

        return read_assets(
            settings_html.__file__, "web", names=settings_html._PAGE_JS_PARTS
        )

    def test_the_control_is_registered_under_its_payload_name(self):
        js = self._js()

        assert "bands: bandsControl," in js
        assert "rangeControl" not in js

    def test_extra_readers_are_collected_on_open(self):
        assert "built.extra" in self._js()

    def test_the_row_forwards_extra_rather_than_swallowing_it(self):
        js = self._js()
        row = js[js.index("function fieldRow") :]
        row = row[: row.index("\n  }")]

        assert "extra: control.extra" in row

    @_NEEDS_NODE
    def test_a_row_built_from_the_real_payload_carries_every_reader_and_its_help(self):
        (track,) = [r for r in _typed_accuracy_rows(_LIVE) if r["control"] == "bands"]
        script = (
            _DOM_STUB
            + _extract("bandsControl", "appendHelp", "helpBlock", "fieldRow")
            + f"""
const CONTROLS = {{bands: bandsControl}};
const textControl = () => ({{node: el("div"), read: () => ""}});
const built = fieldRow({json.dumps(track)}, 0);
console.log(JSON.stringify({{extra: Object.keys(built.extra).sort(), read: built.read(),
                            text: textOf(built.node)}}));
"""
        )
        out = _run_js(script)

        assert out["read"] == 0.9
        assert out["extra"] == sorted(
            [
                "again_threshold",
                "high_threshold",
                "again_ease",
                "fail_ease",
                "pass_ease",
                "high_ease",
            ]
        )
        assert track["help"].split("\n")[0] in out["text"]
