"""A guide as tabs, one per ``##`` section, in the language of Omnia's one switch (item 14)."""

from __future__ import annotations

import base64
from pathlib import Path

import pytest

from omnia.core.language.guides import GuideCatalog
from omnia.core.language.i18n import LANGUAGE_CODES
from omnia.gui.shell.guides.tabs import GuideTabs

_EN = """# Auto Flip

Reviews for you.

![The pane](images/pane.png)

## What it does

- Flips.

## How to use

1. Start.

### A detail

Inside its tab.

## When something looks wrong

| You see | Check |
|---|---|
| x | y |
"""

_VI = """# Auto Flip

Ôn giúp bạn.

## Tác dụng

- Lật thẻ.

## Cách dùng

1. Bắt đầu.

### Một chi tiết

Trong tab của nó.

## Khi có gì đó không đúng

Kiểm tra.
"""


@pytest.fixture
def catalog(tmp_path: Path) -> GuideCatalog:
    folder = tmp_path / "auto-flip"
    (folder / "images").mkdir(parents=True)
    (folder / "images" / "pane.png").write_bytes(b"\x89PNG")
    (folder / "README.md").write_text(_EN, encoding="utf-8")
    (folder / "README.vi.md").write_text(_VI, encoding="utf-8")
    (tmp_path / "plain").mkdir()
    (tmp_path / "plain" / "README.md").write_text("# Plain\n\nJust words.\n")
    return GuideCatalog(tmp_path)


def _payload(catalog: GuideCatalog, slug: str, language: str) -> dict:
    return GuideTabs(catalog, catalog.for_plugin(slug)).payload(language)


class TestADarkTheme:
    """In Anki's dark theme a picture is drawn as its ``.dark`` sibling when there is one."""

    @pytest.fixture
    def dark_catalog(self, catalog: GuideCatalog, tmp_path: Path) -> GuideCatalog:
        (tmp_path / "auto-flip" / "images" / "pane.dark.png").write_bytes(
            b"\x89PNG-dark"
        )
        return catalog

    def _src(self, catalog: GuideCatalog, *, dark: bool) -> str:
        tabs = GuideTabs(catalog, catalog.for_plugin("auto-flip"), dark=dark)
        html = "".join(tab["html"] for tab in tabs.payload("en")["tabs"])
        return html.split('src="', 1)[1].split('"', 1)[0]

    def test_the_dark_sibling_is_drawn_in_the_dark_theme(self, dark_catalog):
        light = self._src(dark_catalog, dark=False)
        dark = self._src(dark_catalog, dark=True)

        assert light != dark
        assert base64.b64decode(dark.split(",", 1)[1]) == b"\x89PNG-dark"

    def test_a_picture_without_one_stays_light_in_the_dark_theme(self, catalog):
        assert self._src(catalog, dark=True) == self._src(catalog, dark=False)


class TestOneTabPerSection:
    @pytest.mark.parametrize(
        "language,titles",
        [
            ("en", ["What it does", "How to use", "When something looks wrong"]),
            ("vi", ["Tác dụng", "Cách dùng", "Khi có gì đó không đúng"]),
        ],
    )
    def test_n_sections_are_n_tabs_in_order_in_the_language(
        self, catalog, language, titles
    ):
        guide = _payload(catalog, "auto-flip", language)

        assert [tab["title"] for tab in guide["tabs"]] == titles
        assert guide["title"] == "Auto Flip"
        assert not guide["fallback"]

    def test_a_guide_with_no_section_is_one_tab(self, catalog):
        guide = _payload(catalog, "plain", "en")

        assert [tab["title"] for tab in guide["tabs"]] == ["Plain"]
        assert guide["tabs"][0]["html"] == "<p>Just words.</p>"

    def test_the_lead_opens_the_first_tab_and_the_title_is_not_drawn(self, catalog):
        first = _payload(catalog, "auto-flip", "en")["tabs"][0]["html"]

        assert first.startswith(
            '<p>Reviews for you.</p><p><img src="data:image/png;base64,'
        )
        assert first.endswith("<ul><li>Flips.</li></ul>")
        assert "<h1>" not in first and "<h2>" not in first

    def test_a_sub_heading_stays_inside_its_tab(self, catalog):
        tabs = _payload(catalog, "auto-flip", "en")["tabs"]

        assert (
            '<h3 data-anchor="a-detail">A detail</h3><p>Inside its tab.</p>'
            in tabs[1]["html"]
        )
        assert "A detail" not in tabs[2]["html"]

    def test_a_page_without_the_language_is_shown_in_english_and_says_so(self, catalog):
        guide = _payload(catalog, "plain", "vi")

        assert guide["fallback"] is True
        assert guide["tabs"][0]["html"] == "<p>Just words.</p>"


class TestOpeningOnAHeading:
    """A link to a heading (``GuideLink.section``/``heading``) opens on its tab, at it."""

    def _guide(self, catalog, language, **place) -> dict:
        return GuideTabs(catalog, catalog.for_plugin("auto-flip")).payload(
            language, **place
        )

    def test_by_default_the_first_tab_at_its_top(self, catalog):
        guide = self._guide(catalog, "en")

        assert (guide["initialTab"], guide["anchor"]) == (0, "")

    @pytest.mark.parametrize(
        "language,anchor", [("en", "a-detail"), ("vi", "một-chi-tiết")]
    )
    def test_the_heading_is_named_in_the_language_shown(
        self, catalog, language, anchor
    ):
        guide = self._guide(catalog, language, section=1, heading=0)

        assert (guide["initialTab"], guide["anchor"]) == (1, anchor)
        assert f'data-anchor="{anchor}"' in guide["tabs"][1]["html"]

    def test_a_section_alone_opens_its_tab_at_the_top(self, catalog):
        guide = self._guide(catalog, "en", section=2)

        assert (guide["initialTab"], guide["anchor"]) == (2, "")

    def test_a_place_out_of_range_opens_the_first_tab(self, catalog):
        guide = self._guide(catalog, "en", section=9, heading=0)

        assert (guide["initialTab"], guide["anchor"]) == (0, "")


class TestEveryShippedGuide:
    """Every plugin guide reads as tabs in both languages: one per ``##`` of its page."""

    @pytest.fixture(scope="class")
    def shipped(self) -> GuideCatalog:
        return GuideCatalog(GuideCatalog.default_root())

    def test_each_reads_as_its_sections(self, shipped):
        import omnia.plugins  # noqa: F401  (runs every @register)
        from omnia.core.registry import get_registered

        slugs = sorted({cls.guide for cls in get_registered().values() if cls.guide})
        assert slugs
        for slug in slugs:
            document = shipped.for_plugin(slug)
            for language in LANGUAGE_CODES:
                text = document.text_in(language)
                expected = [
                    line[3:].strip()
                    for line in text.splitlines()
                    if line.startswith("## ")
                ]
                tabs = GuideTabs(shipped, document).payload(language)["tabs"]
                assert len(tabs) == max(len(expected), 1), (slug, language)
                assert all(tab["html"] for tab in tabs), (slug, language)
