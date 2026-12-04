"""Tests for gui/assets.py's design tokens: the sheet every Omnia page is drawn with."""

from __future__ import annotations

import re

import pytest

from omnia.gui import assets
from omnia.gui.assets import read_asset, with_tokens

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
