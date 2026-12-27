"""Tests for the assembled settings page: its views, its script and stylesheet, its wiring."""

from __future__ import annotations

import json
import re
import shutil

import pytest

from omnia.core.components.config.fields import Band, Bands, ConfigField
from omnia.gui.shell.settings.categories import FEATURE_STYLES
from omnia.gui.shell.settings.document import build_settings_html
from omnia.gui.shell.settings.page import SampleModel
from tests.gui.shell.settings.page.fixtures import feature, section_tab

_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)


def _page_js(html: str) -> str:
    """The page's inlined script ONLY.

    Searching the whole document for a JS snippet is how an assertion becomes theatre: the
    stylesheet and the markup contain the same class names (``.omnia-nav``, ``.omnia-frow``),
    so those substrings are present whether or not any script is.
    """
    return html.split("<script>", 1)[1].split("</script>", 1)[0]


def _css_rule(css: str, selector: str) -> str:
    """The declarations of the ONE rule whose selector list starts with ``selector``."""
    match = re.search(re.escape(selector) + r"[^{,]*\{([^}]*)\}", css)
    assert match, f"no rule found for {selector}"
    return match.group(1)


def _css_block(css: str, selector: str) -> str:
    """The declarations of the rule whose WHOLE selector list is exactly ``selector``.

    :func:`_css_rule` matches a prefix, which cannot tell ``.omnia-tip`` from ``.omnia-tip-h``.
    """
    match = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert match, f"no rule found for {selector}"
    return match.group(1)


def _page_css(html: str) -> str:
    """The page's inlined stylesheet, with comments stripped.

    The comments explain the very rules the assertions below pin, so a naive substring search
    would match the explanation instead of the code.
    """
    css = html.split("<style>", 1)[1].split("</style>", 1)[0]
    return _CSS_COMMENT.sub("", css)


def _groups():
    return [
        (
            "Reviewing",
            [
                feature("auto_flip", name="Auto Flip", enabled=True, active=True),
                feature("audio_speed", name="Audio Speed", configurable=True),
            ],
        ),
        ("AI", [feature("smart_notes", name="Smart Notes", custom=True)]),
    ]


def _view_of(html: str, start: str) -> str:
    """The opening tag of the element whose markup starts with ``start``."""
    at = html.index(start)
    return html[at : html.index(">", at) + 1]


def _samples() -> list[SampleModel]:
    return [
        SampleModel(
            id="vocab",
            title="AnkiVocabulary",
            summary="Three cards per word.",
            status="Installed",
            tone="green",
            has_guide=True,
        ),
        SampleModel(
            id="quiz",
            title="Learning Quiz",
            summary="",
            status="Not installed",
            tone="indigo",
        ),
    ]


def _panes(html: str) -> dict[str, str]:
    """Every pane's opening tag, by plugin id."""
    return {
        match.group(1): match.group(0)
        for match in re.finditer(
            r'<section class="omnia-pane[^"]*" data-pane="([^"]+)"[^>]*>', html
        )
    }


class TestThePage:
    def test_it_opens_on_the_overview_with_every_pane_hidden(self):
        html = build_settings_html(_groups(), dark=False)

        assert 'data-view="overview" data-pane=""' in html
        assert not _view_of(html, '<section class="omnia-overview"').endswith(
            " hidden>"
        )
        panes = _panes(html)
        assert sorted(panes) == [
            "ai:features",
            "audio_speed",
            "auto_flip",
            "omnia:assistant",
            "omnia:sync",
            "settings:AI",
            "smart_notes",
        ]
        assert all(tag.endswith(" hidden>") for tag in panes.values())

    def test_a_view_opens_that_features_pane(self):
        html = build_settings_html(_groups(), dark=False, view="audio_speed")
        panes = _panes(html)

        assert 'data-view="pane" data-pane="audio_speed"' in html
        assert _view_of(html, '<section class="omnia-overview"').endswith(" hidden>")
        assert not panes["audio_speed"].endswith(" hidden>")
        assert panes["auto_flip"].endswith(" hidden>")
        assert re.search(
            r'class="omnia-nav" data-pane="audio_speed"[^>]*aria-current', html
        )

    def test_a_view_the_page_does_not_list_opens_the_overview(self):
        # A pane remembered from a build that had that feature, or a garbled handle.
        html = build_settings_html(_groups(), dark=False, view="gone")

        assert 'data-view="overview" data-pane=""' in html

    def test_the_place_a_language_switch_hands_over_is_in_the_page(self):
        place = {"tab": "", "scroll": 40, "guide": {"id": "auto_flip", "pages": []}}

        html = build_settings_html(_groups(), dark=False, view="auto_flip", place=place)

        assert (
            'window.__OMNIA_PLACE = {"tab": "", "scroll": 40, "guide": '
            '{"id": "auto_flip", "pages": []}};' in html
        )

    def test_without_a_place_the_page_opens_at_the_top(self):
        assert "window.__OMNIA_PLACE = null;" in build_settings_html([], dark=False)

    def test_dark_flag_selects_dark_body_class(self):
        assert '<body class="omnia-dark"' in build_settings_html([], dark=True)
        assert '<body class="omnia-light"' in build_settings_html([], dark=False)

    def test_sidebar_overview_panes_and_results_are_all_in_the_document(self):
        html = build_settings_html(_groups(), dark=False)

        assert html.index('<aside class="omnia-side"') < html.index(
            'id="omnia-overview"'
        )
        assert html.index('id="omnia-overview"') < html.index(
            'aria-labelledby="omnia-pane-title-auto_flip"'
        )
        assert _view_of(html, '<section class="omnia-results"').endswith(" hidden>")

    def test_the_search_index_is_baked_in(self):
        fields = {"audio_speed": [ConfigField("rate", "Rate", "float", 1.0)]}
        js = _page_js(build_settings_html(_groups(), dark=False, fields=fields))
        baked = js.split("window.__OMNIA_SEARCH = ", 1)[1].split(";\n", 1)[0]

        index = json.loads(baked)
        assert {"label": "Rate", "pane": "audio_speed", "key": "rate"}.items() <= next(
            entry for entry in index if entry["key"] == "rate"
        ).items()

    def test_a_label_cannot_end_the_script_early(self):
        fields = {"audio_speed": [ConfigField("x", "</script><b>", "text", "")]}
        js = _page_js(build_settings_html(_groups(), dark=False, fields=fields))

        assert "</script><b>" not in js

    def test_the_samples_are_there_without_any_feature_in_their_category(self):
        # The Sample Library is not a feature (ADR-040): its samples are the category's items.
        html = build_settings_html(_groups(), dark=False, samples=_samples())

        assert ">Samples &amp; study<" in html
        assert 'data-pane="sample:vocab"' in html and 'data-pane="sample:quiz"' in html

    def test_no_native_tooltip_anywhere(self):
        html = build_settings_html(
            [("Reviewing", [feature("a", tooltip="**What it is**\n- x", usage="u")])],
            dark=False,
        )

        assert 'title="' not in html

    def test_with_no_feature_omnias_own_windows_are_still_there(self):
        html = build_settings_html([], dark=False)

        assert 'data-pane="omnia:sync"' in html
        assert "No feature plugins are installed." in html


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
        from omnia.core.registry import registered_features

        return [cls() for cls in registered_features().values()]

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

    They cannot prove the page behaves — that is what the screenshots and the node-driven
    tests do — but they are the only headless guard for the handful of rules that are easy to
    break silently and expensive to notice, so each one pins a rule with a comment saying
    which. Every assertion is scoped to the asset that is supposed to carry it.
    """

    @staticmethod
    def _page() -> str:
        return build_settings_html(_groups(), dark=False)

    def test_a_switch_toggles_and_its_state_is_restated_everywhere(self):
        js = _page_js(self._page())

        assert 'send("toggle"' in js
        # Every switch, dot, row and pane of that feature, matched by attribute.
        for drawn in (
            'withAttr(FEATURE_SWITCH, "data-id"',
            '".omnia-nav-state", "data-id"',
            '".omnia-frow", "data-id"',
        ):
            assert drawn in js, drawn

    def test_the_overview_counts_from_its_own_switches(self):
        # A cached number would drift the moment an enable failed.
        js = _page_js(self._page())
        recount = js[js.index("function recount(") :]

        assert 'querySelectorAll(".omnia-frow")' in recount[: recount.index("\n  }")]
        assert "FEATURE_SWITCH = 'input[role=\"switch\"]'" in js

    def test_python_can_push_into_the_page(self):
        js = _page_js(self._page())
        api = js[js.index("window.omniaSettings = {") :]

        for name in (
            "setActionProgress",
            "setCardProgress",
            "showGuide",
            "setShortcut",
        ):
            assert f"{name}:" in api, name
        assert "setCardState: setFeatureState" in api

    def test_opening_a_pane_asks_python_for_its_settings(self):
        js = _page_js(self._page())

        assert 'send("open-pane"' in js
        assert "buildForm(container, fields)" in js

    def test_a_pane_saves_as_it_changes_with_undo(self):
        js = _page_js(self._page())

        assert "autoApply(form, {" in js
        assert 'send("save-config"' in js and 'send("undo-config"' in js
        assert "SAVE_DELAY_MS = 500" in js

    def test_a_row_opens_from_one_listener_never_two(self):
        # A press on the row's button bubbles to the row; bound on both, it opened twice.
        js = _page_js(self._page())

        assert 'querySelectorAll(".omnia-frow")' in js
        assert 'querySelectorAll(".omnia-frow-open")' not in js

    def test_hidden_views_are_explicitly_display_none(self):
        css = _page_css(self._page())

        assert re.search(r"\.omnia-pane\[hidden\][^{]*\{\s*display:\s*none", css)

    def test_a_folded_group_keeps_its_heading_to_line_gap(self):
        """Folded, a collapsible group's heading sits as far from its one line as open.

        The heading's foot (``.omnia-section-head``'s margin) spaces it from the line
        (``.omnia-section-help``); the rule that drops that foot while folded must skip a group
        with a line (``data-help``), or the line jumps up as the group folds. The folded rows
        stay in the DOM, so ``:last-child`` could never tell the two apart.
        """
        css = _page_css(self._page())
        rules = re.findall(
            r'([^{}]*\[data-open="(?:true|false)"\][^{]*>\s*\.omnia-section-toggle\s*)'
            r"\{([^}]*)\}",
            css,
        )

        folded = [(sel, body) for sel, body in rules if 'data-open="false"' in sel]
        assert folded, "the folded heading's rule is gone"
        for selector, body in rules:
            if "margin" in body or "padding" in body:
                assert (
                    'data-open="false"' in selector
                ), selector  # open: nothing moves it
                assert ":not([data-help])" in selector, selector

    def test_a_group_inside_a_section_has_no_frame_of_its_own(self):
        """One block a section: a group in it, a switch with its groups and their rows are told
        apart by a line, a heading and the indent."""
        css = _page_css(self._page())
        block = re.search(
            r"\.omnia-section-nested, \.omnia-switch-frame \{([^}]*)\}", css
        )
        under_a_switch = re.search(
            r"\.omnia-switch-frame > \.omnia-section-nested \{([^}]*)\}", css
        )
        rows = re.search(
            r"\.omnia-section-nested > \.omnia-field, \.omnia-switch-frame > \.omnia-field "
            r"\{([^}]*)\}",
            css,
        )

        assert block and "background: var(--surface)" in block[1]
        assert "border-radius" not in block[1] and "padding" not in block[1]
        for inner in (under_a_switch, rows):
            assert inner and "border: 0; border-top: 1px solid var(--hairline)" in (
                " ".join(inner[1].split())
            )
            assert "background: none" in inner[1]
        assert 'data-tone="inner"' not in css

    def test_every_block_of_the_sheets_is_closed_once(self):
        """A brace too many swallows the rule after it."""
        css = _page_css(self._page())

        assert css.count("{") == css.count("}")

    def test_reduced_motion_is_honoured(self):
        assert "prefers-reduced-motion" in _page_css(self._page())

    def test_every_custom_property_used_is_one_that_is_defined(self):
        """A `var(--name)` nobody defines resolves to nothing, silently.

        Not a hypothetical: a progress bar once shipped painted with variables this page's
        palette did not have, and was transparent. Two producers besides the sheet are
        legitimate, so both are looked for where they are: Python writes values into inline
        `style` attributes, and the page's script sets the ones that carry a live number.
        """
        html_page = self._page()
        css = _page_css(html_page)
        set_from_js = set(
            re.findall(r'setProperty\(\s*"(--[a-z0-9-]+)"', _page_js(html_page))
        )
        set_inline_by_python = set(re.findall(r"(--[a-z0-9-]+)\s*:", html_page))
        defined = (
            set(re.findall(r"(--[a-z0-9-]+)\s*:", css))
            | set_from_js
            | set_inline_by_python
        )
        used = set(re.findall(r"var\(\s*(--[a-z0-9-]+)", css))

        assert not (used - defined), f"undefined: {sorted(used - defined)}"

    def test_every_feature_hue_is_one_the_tokens_define(self):
        css = _page_css(self._page())

        for plugin_id, style in FEATURE_STYLES.items():
            assert f'[data-hue="{style.hue}"]' in css, plugin_id

    def test_the_popover_is_placed_inside_the_window_by_script(self):
        js = _page_js(self._page())

        assert "omnia-tip-above" in js  # flips above when there is no room below
        assert "--tip-dx" in js  # nudged back inside the window's side edges
        assert "omnia-tip-pinned" in js  # slid inside the window when neither side fits
        assert "maxHeight" in js  # scrolls only when the window is shorter than it

    def test_the_popover_width_stays_readable(self):
        rule = _css_block(_page_css(self._page()), ".omnia-tip")
        width = int(re.search(r"max-width:\s*min\((\d+)px", rule).group(1))

        assert 360 <= width <= 420

    def test_the_view_follows_the_window(self):
        # A fixed-width view stayed a block on the left of a maximised window, its switches and
        # controls far from the window's edge. It fills the width up to a maximum, centred, and
        # the help keeps a readable line inside it.
        css = _page_css(self._page())
        content = _css_block(css, ".omnia-content")
        width = int(re.search(r"max-width:\s*(\d+)px", content).group(1))

        assert 1200 <= width <= 1320
        assert "margin: 0 auto" in content
        assert "clamp(" in content  # the padding grows with the window
        assert re.search(r"\.omnia-field-help,[^{]*\{\s*max-width:\s*80ch", css)

    def test_the_page_is_drawn_on_omnias_tokens(self):
        css = _page_css(self._page())

        # The tokens first, so the page's own rules read them; the page names no palette.
        assert css.index("--canvas:") < css.index(".omnia-app {")
        assert "--bg-top" not in css and "--card-top" not in css

    def test_no_control_wears_a_gradient(self):
        # One accent, flat (UI_DESIGN §4): the only gradients left draw a value — the slider's
        # filled share and the hatching of a band switched off — or a feature's live preview —
        # its stage's tint and dot grid, and the audio Auto Flip waits for — never a
        # control's paint.
        css = _page_css(self._page())
        painted = {
            selector.strip()
            for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
            if "gradient(" in body
        }

        assert painted == {
            ".omnia-range::-webkit-slider-runnable-track",
            '.omnia-bands-seg[aria-pressed="false"]::before',
            ".omnia-hero::before",
            ".omnia-af-audio",
        }

    def test_nothing_lifts_on_hover(self):
        css = _page_css(self._page())
        hovers = [
            body
            for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
            if ":hover" in selector
        ]

        assert hovers
        assert not [body for body in hovers if "transform" in body]

    def test_the_tiles_and_cards_left_no_rules_behind(self):
        css = _page_css(self._page())

        for gone in (".omnia-tile", ".omnia-card", ".omnia-landing", ".omnia-back"):
            assert gone not in css, gone

    def test_the_form_sections_still_have_their_producer(self):
        page = self._page()

        assert ".omnia-section" in _page_css(page)
        assert 'el("section", "omnia-section")' in _page_js(page)


class TestTheDialogAnswersThePage:
    """An op the page sends that nothing answers is an inert control, silently."""

    @staticmethod
    def _handlers():
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.gui.shell.settings.dialog import HANDLERS, SettingsDialog

        return HANDLERS, SettingsDialog

    def test_every_op_the_page_sends_has_a_handler(self):
        handlers, _dialog = self._handlers()
        js = _page_js(build_settings_html(_groups(), dark=False))
        sent = set(re.findall(r'send\(\s*"([a-z-]+)"', js))

        assert sent, "no literal op found in the page JS"
        assert sent <= set(handlers), sorted(sent - set(handlers))

    def test_nothing_on_the_page_opens_a_window_of_its_own(self):
        # Every item opens a pane in this window (decision item 8): no window entry is left.
        html = build_settings_html(
            _groups(),
            dark=False,
            settings_tabs={"Grading": [section_tab("x")]},
            samples=_samples(),
        )

        assert "data-action=" not in html

    def test_the_handler_map_names_methods_that_exist(self):
        handlers, dialog = self._handlers()

        for op, method in handlers.items():
            assert callable(getattr(dialog, method, None)), f"{op!r} names {method}"

    def test_the_js_renders_every_control_the_payload_can_ask_for(self):
        # Python decides which control a field gets; a name it can produce and this page cannot
        # draw is a settings row that silently is not there.
        from omnia.gui.shell.settings.form import CONTROLS

        js = _page_js(build_settings_html(_groups(), dark=False))
        for control in CONTROLS:
            assert f"{control}:" in js or f'"{control}"' in js, control

    def test_both_numeric_controls_clamp_what_they_read(self):
        """A control whose bounds are only advisory writes a value the settings model refuses.

        `min`/`max` on an `<input>` drive `:invalid` STYLING; `.value` still returns whatever
        was typed. A section saved out of bounds leaves the plugin unloadable, so both numeric
        controls clamp what they hand back.
        """
        js = _page_js(build_settings_html(_groups(), dark=False))

        for control in ("sliderControl", "numberControl"):
            start = js.index("function " + control)
            body = js[start : js.index("\n  function ", start + 1)]
            assert "Math.max" in body and "Math.min" in body, control


class TestTheGradingCategory:
    """Settings that are not features are tabs of their category's settings pane (ADR-041)."""

    def test_its_settings_are_a_gear_on_its_heading_and_a_pane(self):
        html = build_settings_html(
            [("Grading", [feature("answer_grading", group="Grading")])],
            dark=False,
            settings_tabs={"Grading": [section_tab("display_interval")]},
        )

        # The sidebar's gear and the overview's button; never an item among its features.
        assert html.count('data-pane="settings:Grading"') == 3
        assert 'data-action="category-settings"' not in html
        assert "settings:Grading" in _panes(html)

    def test_a_category_without_settings_sections_has_none(self):
        assert "settings:Grading" not in build_settings_html(_groups(), dark=False)

    def test_the_page_can_open_on_it(self):
        html = build_settings_html(
            [("Grading", [feature("answer_grading", group="Grading")])],
            dark=False,
            view="settings:Grading",
            settings_tabs={"Grading": [section_tab("display_interval")]},
        )

        assert 'data-view="pane" data-pane="settings:Grading"' in html
        assert not _panes(html)["settings:Grading"].endswith(" hidden>")

    def test_it_lists_only_its_features_never_its_settings(self):
        import omnia.plugins  # noqa: F401  (runs every @register)
        from omnia.core.manager import group_plugins
        from omnia.core.registry import registered_features
        from omnia.gui.shell.settings.categories import category_order

        plugins = [cls() for cls in registered_features().values()]
        grouped = group_plugins(plugins, order=category_order())
        html = build_settings_html(
            [(name, [feature(p.id) for p in members]) for name, members in grouped],
            dark=False,
        )
        panes = set(
            re.findall(r'<section class="omnia-pane[^"]*" data-pane="([^"]+)"', html)
        )
        real = {p.id for p in plugins if p.group == "Grading"}

        assert "grading_status" not in panes and "display_interval" not in panes
        assert real and real <= panes


class TestEachSampleIsAPane:
    """Each sample is an item of the Samples category with a pane of its own (item 11)."""

    def test_each_sits_in_the_samples_category_with_no_switch(self):
        html = build_settings_html(_groups(), dark=False, samples=_samples())
        side = html[html.index('<aside class="omnia-side"') : html.index("</aside>")]

        assert side.index(">Samples &amp; study<") < side.index(
            'data-pane="sample:vocab"'
        )
        assert side.index('data-pane="sample:vocab"') < side.index(
            'data-pane="sample:quiz"'
        )
        assert 'data-pane="sample_library"' not in html
        row = html[html.index('data-sample="vocab"') :]
        row = row[: row.index("</div>")]
        assert 'role="switch"' not in row and ">Installed<" in row

    def test_the_grid_has_no_samples_feature_left(self):
        import omnia.plugins  # noqa: F401 - registers every plugin
        from omnia.core.manager import group_plugins
        from omnia.core.registry import registered_features

        groups = group_plugins([cls() for cls in registered_features().values()])
        assert "Samples & study" not in [name for name, _ in groups]

    def test_its_pane_has_its_guide_its_summary_and_a_body_drawn_when_it_opens(self):
        html = build_settings_html(_groups(), dark=False, samples=_samples())
        start = html.index('data-pane="sample:vocab" data-kind="sample"')
        pane = html[start : html.index("</section>", start)]

        assert 'class="omnia-guide" data-id="sample:vocab"' in pane
        assert "Three cards per word." in pane
        assert '<div class="omnia-sample" data-sample="vocab"></div>' in pane
        assert (
            "omnia-guide"
            not in html[
                html.index('data-pane="sample:quiz" data-kind="sample"') :
            ].split("</section>", 1)[0]
        ), "a sample with no guide offers none"

    def test_the_page_can_open_on_a_sample(self):
        html = build_settings_html(
            _groups(), dark=False, view="sample:vocab", samples=_samples()
        )

        assert 'data-view="pane" data-pane="sample:vocab"' in html
        assert not _panes(html)["sample:vocab"].endswith(" hidden>")


class TestTheSamplesCategorysPanes:
    """One Samples item with the open sample nested under it, and the Features pane."""

    def _tabs(self):
        from omnia.gui.shell.settings.categories import feature_style
        from omnia.gui.shell.settings.page import SectionTab

        return [
            SectionTab(
                id="thread_view",
                name="Conversation View",
                description="",
                style=feature_style("thread_view", "Samples & study"),
            )
        ]

    def _nested(self, html: str) -> list[str]:
        return re.findall(
            r'class="omnia-nav omnia-nav-child" data-pane="([^"]+)"[^>]*?(?<! hidden)>',
            html,
        )

    def test_the_samples_item_replaces_one_item_per_sample(self):
        html = build_settings_html(_groups(), dark=False, samples=_samples())
        side = html[html.index('<aside class="omnia-side"') : html.index("</aside>")]

        assert re.findall(r'class="omnia-nav" data-pane="(sample[^"]*)"', side) == [
            "samples:library"
        ]
        assert self._nested(html) == []

    def test_the_page_opens_on_either_pane(self):
        for view in ("samples:library", "samples:features"):
            html = build_settings_html(
                _groups(),
                dark=False,
                view=view,
                samples=_samples(),
                sample_features=self._tabs(),
            )

            assert f'data-view="pane" data-pane="{view}"' in html
            assert not _panes(html)[view].endswith(" hidden>")

    def test_a_page_drawn_again_keeps_the_sample_nested(self):
        html = build_settings_html(
            _groups(),
            dark=False,
            view="auto_flip",
            samples=_samples(),
            open_sample="sample:quiz",
        )

        assert self._nested(html) == ["sample:quiz"]

    def test_a_page_opened_on_a_sample_nests_it(self):
        html = build_settings_html(
            _groups(), dark=False, view="sample:vocab", samples=_samples()
        )

        assert self._nested(html) == ["sample:vocab"]

    def test_the_features_pane_is_searched(self):
        html = build_settings_html(
            _groups(), dark=False, samples=_samples(), sample_features=self._tabs()
        )
        index = json.loads(
            html[
                html.index("window.__OMNIA_SEARCH = ")
                + 24 : html.index(";\n", html.index("window.__OMNIA_SEARCH"))
            ]
        )

        assert {e["pane"] for e in index} >= {
            "samples:library",
            "samples:features",
            "sample:vocab",
            "sample:quiz",
        }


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

    import omnia.gui.shell.kit.assets as assets
    import omnia.gui.shell.settings.document as settings_html
    from omnia.gui.shell.kit.assets import read_asset, read_assets

    source = read_assets(
        settings_html.__file__, "web", names=settings_html._PAGE_JS_PARTS
    )
    # The page's `t()` comes from web/i18n.js, which every page builder prepends (with_i18n),
    # and a row's ⓘ from web/info-marker.js, which the page puts before its own script.
    out = [
        read_asset(assets.__file__, "web", "i18n.js"),
        read_asset(assets.__file__, "web", "info-marker.js"),
    ]
    for name in names:
        found = re.search(r"  function " + name + r"\(.*?\n  \}", source, re.S)
        assert found, f"{name} moved"
        out.append(found.group(0).replace("  function ", "function ", 1))
    return "\n".join(out)


def _run_js(script: str) -> dict:
    import json
    import subprocess

    # On stdin, not `-e`: the script outgrows Windows' 32k command line (WinError 206).
    result = subprocess.run(
        ["node", "-"],
        input=script,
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
        from omnia.gui.shell.settings.form.fields import field_payloads

        return field_payloads(fields, values or {})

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

    def test_a_toggled_band_needs_its_on_value(self):
        with pytest.raises(ValueError, match="on value"):
            Band("a", "A")

    def test_fixed_bands_need_no_fields_and_carry_none(self):
        spec = Bands(
            title="Track",
            cutoffs=("low", "mid"),
            bands=(Band("", "A", tone="danger"), Band("", "B"), Band("", "C")),
        )
        fields = [
            ConfigField("low", "Low", "float", 0.2, "", (), 0.0, 1.0),
            ConfigField("mid", "Mid", "float", 0.5, "", (), 0.0, 1.0, bands=spec),
        ]
        (track,) = self._payloads(fields)

        assert all(band.fixed for band in spec.bands)
        assert track["control"] == "bands"
        assert [
            (b["key"], b["label"], b["fixed"], b["help"], b["tone"])
            for b in track["bands"]
        ] == [
            ("", "A", True, "", "danger"),
            ("", "B", True, "", ""),
            ("", "C", True, "", ""),
        ]


def _voice_answer_rows(values):
    from omnia.core.components.config.schema import schema_from_model
    from omnia.gui.shell.settings.form.fields import field_payloads
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

    return field_payloads(schema_from_model(VoiceAnswerSettings), values)


#: The values the settings track was designed against: Again below 0.4, pass at 0.9, Easy only
#: for a perfect answer.
_LIVE = {"again_threshold": 0.4, "threshold": 0.9, "high_threshold": 1.0}


def _all_answer_grading_rows(values):
    from omnia.core.components.config.schema import schema_from_model
    from omnia.gui.shell.settings.form.fields import field_payloads
    from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

    return field_payloads(schema_from_model(AnswerGradingSettings), values)


def _answer_grading_rows(values):
    """Answer Grading's Typing rows (the track these tests were designed against)."""
    return [
        row
        for row in _all_answer_grading_rows(values)
        if not row["key"].startswith("choice_")
    ]


class TestTheChoiceSectionDrawsATrackWithoutToggles:
    """ADR-094: Again, Hard, Good between two marks; no band can be switched off."""

    def test_its_rows(self):
        rows = _all_answer_grading_rows({})
        keys = [row["key"] for row in rows]

        assert keys[keys.index("choice_hard_from") :] == [
            "choice_hard_from",
            "choice_slow_seconds",
            "choice_slow_penalty",
            "show_stats",  # its own Statistics section, after Choice: it covers both
        ]
        (track,) = [row for row in rows if row["key"] == "choice_hard_from"]
        assert track["control"] == "bands"
        assert [c["key"] for c in track["cutoffs"]] == [
            "choice_hard_from",
            "choice_good_from",
        ]
        assert [b["key"] for b in track["bands"]] == ["", "", ""]


class TestTypedAccuracyDrawsOneBandsTrack:
    """End to end from the real settings model: the declaration is the load-bearing half."""

    def test_seven_settings_one_row(self):
        rows = _answer_grading_rows(_LIVE)
        track = rows[0]

        assert [row["key"] for row in rows] == [
            "threshold",
            "case_sensitive",
            "show_stats",
        ]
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
        # Every band keeps its switch to "No" (Voice Answer's bands are fixed; these are not).
        assert [b["fixed"] for b in track["bands"]] == [False] * 4
        assert track["offLabel"] == "No"

    def test_the_stored_values_reach_the_payload(self):
        track = _answer_grading_rows({**_LIVE, "pass_ease": "no"})[0]

        assert [c["value"] for c in track["cutoffs"]] == [0.4, 0.9, 1.0]
        assert [b["value"] for b in track["bands"]] == ["again", "hard", "no", "easy"]


_NEEDS_NODE = pytest.mark.skipif(
    shutil.which("node") is None,
    reason="needs a JS engine; CI runners all ship node, a contributor's box may not",
)


def _drive(values, steps=(), closable=True, rows_of=None):
    """Open the shipped `bandsControl` on Answer Grading's real payload and apply `steps`.

    The payload is built by Python from the real model, so a test cannot pass against a shape
    the page never receives. Steps, applied in order through the control's OWN listeners:

    * ``["drag", i, down_x, [move_x, ...]]`` — press handle ``i``, move, release. The stub
      track is 100px over the 0..1 scale, so x is the value in percent;
    * ``["key", i, key]`` — a keydown on handle ``i``;
    * ``["click", j]`` / ``["chip", j]`` — click band ``j``'s segment, or its chip;
    * ``["overflow", j]`` — make segment ``j``'s label wider than the segment, then fire the
      track's resize observer, as a real layout would.

    ``closable=False`` clears ``topClosedValue``, giving a track whose top band cannot close.
    ``rows_of`` builds the payload from another real model (Answer Grading's by default).

    Returns what Save would write (``values``), plus each handle and segment as drawn.
    """
    rows = (rows_of or _answer_grading_rows)(values)
    (track,) = [r for r in rows if r["control"] == "bands"]
    if not closable:
        track["topClosedValue"] = None
    script = _DOM_STUB + _extract("bandsControl") + f"""
const field = {json.dumps(track)};
const built = bandsControl(field);
const handles = NODES.filter((n) => n.attrs.role === "slider");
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
  }} else if (kind === "click") {{
    segs[i]._on.click && segs[i]._on.click();
  }} else if (kind === "chip") {{
    chips[i]._on.click && chips[i]._on.click();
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
                                  label: h.attrs["aria-label"], value: textOf(h),
                                  title: h.title}})),
  inputs: NODES.filter((n) => n.tag === "input").length,
  segs: segs.map((s) => ({{text: textOf(s), hidden: s.hidden, type: s.type, tag: s.tag,
                           pressed: s.attrs["aria-pressed"], label: s.attrs["aria-label"],
                           left: s.style.left, width: s.style.width,
                           tone: s.attrs["data-tone"] || "", fit: s.attrs["data-fit"]}})),
  chips: chips.map((c) => ({{name: textOf(c.children[0]), range: textOf(c.children[1]),
                             hidden: c.hidden, type: c.type, pressed: c.attrs["aria-pressed"],
                             label: c.attrs["aria-label"], tone: c.attrs["data-tone"] || ""}})),
  titles: NODES.filter((n) => n.title).map((n) => n.className),
  markers: NODES.filter((n) => n.className === "omnia-im")
    .map((m) => m.children[0].attrs["aria-label"]),
  chipItems: NODES.filter((n) => n.className === "omnia-bands-chip-item")
    .map((n) => ({{hidden: n.hidden, info: n.children.length > 1}})),
  marks: NODES.filter((n) => n.className === "omnia-bands-mark").length,
  legends: NODES.filter((n) => n.className === "omnia-bands-legend").length,
  described: NODES.filter((n) => n.className === "omnia-bands-handle")
    .map((n) => n.attrs["aria-description"] || ""),
}}));
"""
    return _run_js(script)


def _cutoffs(read):
    v = read["values"]
    return (v["again_threshold"], v["threshold"], v["high_threshold"])


@_NEEDS_NODE
class TestAFixedBandTrack:
    """Voice Answer's bands always grade: nothing on the track switches one to "No"."""

    _STORED = {"hard_from": 0.5, "good_from": 0.8, "easy_from": 0.95}

    def _drive(self, steps=()):
        return _drive(self._STORED, steps, rows_of=_voice_answer_rows)

    def test_the_bands_are_drawn_without_a_switch(self):
        read = self._drive()

        assert [s["text"] for s in read["segs"]] == ["Again", "Hard", "Good", "Easy"]
        # Not buttons, and nothing pressed or unpressed (JSON drops what the page never set).
        assert {(s["tag"], s.get("pressed")) for s in read["segs"]} == {("div", None)}
        assert {(c.get("type"), c.get("pressed")) for c in read["chips"]} == {
            (None, None)
        }

    def test_a_click_changes_nothing_and_only_the_cutoffs_are_saved(self):
        read = self._drive([["click", 1], ["chip", 2]])

        assert read["values"] == self._STORED
        assert [s["text"] for s in read["segs"]] == ["Again", "Hard", "Good", "Easy"]

    def test_its_handles_still_drag(self):
        read = self._drive([["drag", 2, 95, [90]]])

        assert read["values"]["easy_from"] == 0.9

    def test_its_chips_name_each_band_with_its_range_in_percent(self):
        chips = self._drive()["chips"]

        assert [(c["name"], c["range"]) for c in chips] == [
            ("Again", "0\u201349%"),
            ("Hard", "50\u201379%"),
            ("Good", "80\u201394%"),
            ("Easy", "95\u2013100%"),
        ]

    def test_easy_dragged_to_the_end_is_100_percent_only_and_stays_visible(self):
        read = self._drive([["drag", 2, 95, [120]]])

        assert read["values"]["easy_from"] == 1.0
        assert read["segs"][3]["hidden"] is False
        assert "calc(100% - var(--omnia-bands-sliver))" in read["segs"][3]["left"]
        assert [(c["name"], c["range"]) for c in read["chips"]][2:] == [
            ("Good", "80\u201399%"),
            ("Easy", "100% only"),
        ]

    def test_easy_pulled_back_from_the_end_starts_where_it_is_left(self):
        read = self._drive([["drag", 2, 95, [120]], ["drag", 2, 100, [95]]])

        assert read["values"]["easy_from"] == 0.95
        assert read["chips"][3]["range"] == "95\u2013100%"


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

    def test_each_handle_shows_its_stored_value(self):
        read = _drive(
            {"again_threshold": 0.42, "threshold": 0.72, "high_threshold": 0.93}
        )

        assert [h["value"] for h in read["handles"]] == ["0.42", "0.72", "0.93"]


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

    def test_an_arrow_moves_the_mark_and_its_value_label_follows(self):
        read = _drive(_LIVE, [["key", 1, "ArrowLeft"], ["key", 1, "ArrowLeft"]])

        assert read["values"]["threshold"] == 0.8
        assert read["handles"][1]["value"] == "0.8"
        assert read["handles"][1]["title"].startswith("Pass mark 0.8")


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

    def test_a_closed_top_handle_shows_off_above_it(self):
        read = _drive({"threshold": 0.7})

        assert read["handles"][2]["value"] == "off"
        assert read["handles"][2]["title"].startswith("Easy from: off")

    def test_closing_by_dragging_past_the_end_shows_off_and_reopening_a_value(self):
        shut = _drive(_LIVE, [["drag", 2, 100, [110]]])
        back = _drive(_LIVE, [["drag", 2, 100, [110]], ["drag", 2, 115, [114, 95]]])

        assert shut["handles"][2]["value"] == "off"
        assert back["handles"][2]["value"] == "0.95"

    def test_each_handle_shows_its_value_and_names_its_cutoff_in_a_tooltip(self):
        handles = _drive(_LIVE)["handles"]

        assert [h["value"] for h in handles] == ["0.4", "0.9", "1"]
        # The value label shows what the screen reader is told, not a rounded copy.
        assert [h["value"] for h in handles] == [h["text"] for h in handles]
        assert [h["title"].split("\n")[0] for h in handles] == [
            "Again below 0.4",
            "Pass mark 0.9",
            "Easy from 1",
        ]

    def test_a_dragged_handle_updates_its_value(self):
        read = _drive(_LIVE, [["drag", 0, 40, [55]]])

        assert read["handles"][0]["value"] == "0.55"

    def test_no_number_box_is_drawn(self):
        assert _drive(_LIVE)["inputs"] == 0

    def test_each_handle_is_named_after_its_cutoff(self):
        labels = [h["label"] for h in _drive(_LIVE)["handles"]]

        assert labels == ["Again below", "Pass mark", "Easy from"]


@_NEEDS_NODE
class TestWhatABandMeansIsBehindAnInfoMarker:
    """A band's and a cutoff's explanation is an ⓘ the keys reach, never a pointer-only title.

    A handle's tooltip repeats its cutoff's help for a pointer; the legend's ⓘ still holds it.
    """

    def test_only_the_handles_carry_a_title(self):
        assert _drive(_LIVE)["titles"] == ["omnia-bands-handle"] * 3

    def test_a_handle_tooltip_carries_its_cutoffs_help_but_the_leads(self):
        (track,) = [r for r in _answer_grading_rows(_LIVE) if r["control"] == "bands"]
        handles = _drive(_LIVE)["handles"]

        for handle, cutoff in zip(handles, track["cutoffs"], strict=True):
            if cutoff["label"] == "Pass mark":
                # The lead prints its help under the row; its tooltip is the name alone.
                assert "\n" not in handle["title"]
                assert handle["title"].startswith("Pass mark ")
            else:
                assert cutoff["help"] and cutoff["help"] in handle["title"]

    def test_every_band_has_a_marker_and_no_legend_repeats_the_cutoffs(self):
        read = _drive(_LIVE)

        assert sorted(read["markers"]) == sorted(
            ["About “Again”", "About “Hard”", "About “Good”", "About “Easy”"]
        )
        # The cutoffs are named by their handles' tooltips; no row under the chips repeats them.
        assert read["marks"] == 0 and read["legends"] == 0

    def test_a_cutoffs_help_is_its_handles_description_but_the_leads(self):
        (track,) = [r for r in _answer_grading_rows(_LIVE) if r["control"] == "bands"]
        described = _drive(_LIVE)["described"]

        for text, cutoff in zip(described, track["cutoffs"], strict=True):
            if cutoff["label"] == "Pass mark":
                assert text == ""  # printed under the row already
            else:
                assert cutoff["help"] and text == cutoff["help"]

    def test_a_hidden_band_hides_its_marker_with_its_chip(self):
        items = _drive({})["chipItems"]  # no Again band, no Easy band

        assert [i["hidden"] for i in items] == [True, False, False, True]
        assert all(i["info"] for i in items)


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

    def test_its_top_handle_shows_a_value_never_off(self):
        read = _drive(self._STORED, [["drag", 2, 95, [120]]], closable=False)

        assert read["handles"][2]["value"] == "1"

    def test_its_top_band_at_the_end_keeps_a_sliver(self):
        # An open top band never vanishes: at the end it is "a perfect score only".
        read = _drive(self._STORED, [["drag", 2, 95, [120]]], closable=False)

        assert read["segs"][3]["hidden"] is False
        assert all(h["left"].startswith("min(") for h in read["handles"])
        assert read["chips"][3]["range"] == "1.0"


class TestTheBandsControlIsWiredIn:
    def _js(self) -> str:
        import omnia.gui.shell.settings.document as settings_html
        from omnia.gui.shell.kit.assets import read_assets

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

        # The control's extra readers, plus an inline number's (``inline_with``).
        assert "Object.assign({}, control.extra || {})" in row
        assert "extra: extra" in row

    @_NEEDS_NODE
    def test_a_row_built_from_the_real_payload_carries_every_reader_and_its_help(self):
        (track,) = [r for r in _answer_grading_rows(_LIVE) if r["control"] == "bands"]
        script = (
            _DOM_STUB
            + _extract(
                "bandsControl",
                "appendHelp",
                "helpBlock",
                "isWide",
                "fieldRow",
                "guideLink",
            )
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
        # The row's one line: the help's first sentence; the whole explanation is behind the
        # ⓘ after its name.
        assert track["help"] and track["help"] in out["text"]
        assert track["help"] in track["info"] and track["info"] != track["help"]
