"""Tests for gui/shell/kit/assets.py's design tokens: the sheet every Omnia page is drawn with."""

from __future__ import annotations

import re

import pytest

from omnia.gui.shell.kit import assets
from omnia.gui.shell.kit.assets import read_asset, with_tokens
from tests.conftest import SRC_ROOT

_COMMENT = re.compile(r"/\*.*?\*/", re.S)


def _tokens() -> str:
    return _COMMENT.sub("", read_asset(assets.__file__, "web", "tokens.css"))


def _theme(name: str) -> dict[str, str]:
    block = re.search(r"body\." + name + r"\s*\{(.*?)\}", _tokens(), re.S)
    assert block, f"theme block body.{name} moved"
    return dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", block.group(1)))


def _rgb(hex_colour: str) -> tuple[int, int, int]:
    h = hex_colour.strip().lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


class TestWithTokens:
    def test_the_tokens_come_before_the_pages_own_sheet(self):
        css = with_tokens(".page { color: var(--fg); }")

        assert css.index("--canvas:") < css.index(".page {")
        assert css.endswith(".page { color: var(--fg); }")


class TestTheTokens:
    def test_both_themes_define_the_same_tokens(self):
        # A token only one theme defines resolves to nothing in the other, silently: the
        # control is there, and has no colour.
        assert set(_theme("omnia-light")) == set(_theme("omnia-dark"))

    @pytest.mark.parametrize("theme", ["omnia-light", "omnia-dark"])
    def test_every_tint_triplet_is_its_base_colour(self, theme):
        # Tints are rgba(var(--x-rgb), a) because the QtWebEngine floor has no color-mix().
        # A triplet is a second copy of its colour, so change --accent and every tint would keep
        # the old hue; this re-derives each one from its base instead.
        tokens = _theme(theme)
        triplets = {k: v for k, v in tokens.items() if k.endswith("-rgb")}
        assert (
            len(triplets) >= 8
        ), f"expected the accent, status and grade triplets: {triplets}"

        for name, value in triplets.items():
            base = tokens[name[: -len("-rgb")]]
            channels = tuple(int(part) for part in value.split(","))
            assert channels == _rgb(base), f"{theme} {name} drifted from {base}"

    def test_the_type_scale_and_spacing_are_shared_by_both_themes(self):
        # Declared once on body, not per theme: size and rhythm do not change with the theme.
        shared = re.search(r"(?m)^body\s*\{(.*?)\}", _tokens(), re.S)
        assert shared
        for token in (
            "--font:",
            "--t-body:",
            "--t-title:",
            "--s4:",
            "--r-group:",
            "--dur:",
        ):
            assert token in shared.group(1), token


#: Omnia's web windows besides the settings page: each is drawn on the same tokens.
_WINDOW_SHEETS = [
    ("intelligence/smart_notes", "web/page.css"),
    ("intelligence/settings", "web/page.css"),
    ("shell/sync", "web/page.css"),
    ("shell/sync/offer", "web/page.css"),
    ("progress/cultivation", "web/page.css"),
]


def _sheet(package: str, rel: str) -> str:
    gui = SRC_ROOT / "omnia" / "gui"
    return _COMMENT.sub("", (gui / package / rel).read_text(encoding="utf-8"))


class TestEveryWindowIsDrawnOnTheTokens:
    """Smart Notes, AI settings, Sync and Cultivation read as one add-on with the settings page."""

    @pytest.mark.parametrize("package,rel", _WINDOW_SHEETS)
    def test_no_window_carries_a_palette_of_its_own(self, package, rel):
        # The palette is the tokens', in both themes; a page that defined its own drifted.
        assert not re.search(r"body\.omnia-(light|dark)\s*\{", _sheet(package, rel))

    @pytest.mark.parametrize("package,rel", _WINDOW_SHEETS)
    def test_every_colour_it_names_is_a_token(self, package, rel):
        used = set(re.findall(r"var\(\s*(--[\w-]+)", _sheet(package, rel)))
        defined = set(re.findall(r"(--[\w-]+)\s*:", _tokens() + _sheet(package, rel)))
        # Set by a page's script for a live value, or by the hue table on an ancestor.
        live = {"--depth", "--hue", "--hue-rgb"}

        assert not (used - defined - live), sorted(used - defined - live)

    @pytest.mark.parametrize("package,rel", _WINDOW_SHEETS)
    def test_no_control_is_painted_with_a_gradient_of_its_own(self, package, rel):
        # Gradients left draw a value (a stage's tint and dot grid, a partial tick), never a
        # button, a title or a tab.
        painted = {
            selector.strip()
            for selector, body in re.findall(
                r"([^{}]+)\{([^{}]*)\}", _sheet(package, rel)
            )
            if "gradient(" in body
        }
        allowed = {
            ".sn-models::before",
            ".sn-acct-default::before",
            ".sn-graph-scroll",
            ".offer-partial > .offer-name::before",
        }

        assert painted <= allowed, sorted(painted - allowed)

    def test_each_builder_puts_the_tokens_first(self):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()  # gui/shell/sync and gui/progress/cultivation import their Qt windows
        from omnia.gui.intelligence.settings.document import build_ai_settings_html
        from omnia.gui.intelligence.smart_notes.document import build_smart_notes_html
        from omnia.gui.progress.cultivation.page import build_cultivation_html
        from omnia.gui.shell.sync.document import PanelState, build_sync_html

        for page in (
            build_smart_notes_html(dark=False),
            build_ai_settings_html(dark=True),
            build_sync_html(PanelState(), dark=False),
            build_cultivation_html(dark=True, settings={}),
        ):
            css = page.split("<style>", 1)[1]
            assert css.index("--canvas:") < css.index("</style>")


def _rules(css: str) -> dict[str, str]:
    """Each selector of ``css`` -> the declarations of the rule(s) it heads."""
    rules: dict[str, str] = {}
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        for selector in selectors.split(","):
            key = " ".join(selector.split())
            rules[key] = rules.get(key, "") + body
    return rules


class TestTheDataTable:
    """``.omnia-table``: the one style every Omnia table of records is drawn with.

    The AI usage table's headers read left over right-aligned figures, and Cultivation's own
    header rule outranked the class that right-aligned its figure headers; in a full-width
    table each heading then sat far from its values, the more so the wider the window.
    """

    def test_a_figure_column_reads_right_in_tabular_digits(self):
        rule = _rules(_tokens())[".omnia-table .omnia-num"]

        assert re.search(r"text-align:\s*right", rule)
        assert re.search(r"font-variant-numeric:\s*tabular-nums", rule)

    def test_the_figure_rule_outranks_the_header_rule(self):
        # Two classes (0,2,0) beat a class and a type (0,1,1): a figure header reads right.
        # `.omnia-num` alone would lose to `.omnia-table th`, which is how Cultivation's did.
        rules = _rules(_tokens())

        assert re.search(r"text-align:\s*left", rules[".omnia-table th"])
        assert ".omnia-num" not in rules

    @pytest.mark.parametrize("column", [".omnia-num", ".omnia-fit"])
    def test_a_figure_or_fit_column_is_as_wide_as_its_content(self, column):
        # The spare width goes to the text columns, so a heading stays over its values at any
        # window width.
        rule = _rules(_tokens())[f".omnia-table {column}"]

        assert re.search(r"width:\s*1%", rule)
        assert re.search(r"white-space:\s*nowrap", rule)

    @pytest.mark.parametrize("package,rel", _WINDOW_SHEETS)
    def test_no_window_restyles_it(self, package, rel):
        assert ".omnia-table" not in _sheet(package, rel)


class TestScopedTokens:
    """The kit's tokens set on a part of a page Omnia does not own (the reviewer's panel)."""

    def test_the_scale_and_light_palette_on_the_scope_the_dark_one_on_night_mode(self):
        from omnia.gui.shell.kit.assets import scoped_tokens

        css = scoped_tokens("#panel", (".nightMode #panel", ".night_mode #panel"))
        light, dark = css.split("}\n", 1)
        assert light.startswith("#panel {")
        assert "--t-body: 13px" in light and "--s3: 12px" in light
        assert "--canvas: #f5f5f5" in light
        assert dark.startswith(".nightMode #panel, .night_mode #panel {")
        assert "--canvas: #2a2a2b" in dark and "--t-body" not in dark
        assert "/*" not in css
