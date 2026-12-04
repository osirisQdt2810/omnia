"""Every feature card says how to start, and its Details guide ships in English and Vietnamese.

Registry-wide, so a new plugin cannot land without its ``usage`` line and its guide: the card's
(i) popover shows ``usage`` under "How to use", and "Details →" opens ``docs/guidance/<guide>``
through :class:`~omnia.gui.guides.catalog.GuideCatalog`. The guides themselves are read from the
repo's real ``docs/guidance`` (the folder the add-on ships as ``guidance/``), so a broken link or
a translation that dropped a section fails here rather than in the reader's window.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from omnia.core.i18n import Text
from omnia.gui.guides.catalog import EXTERNAL_SCHEMES, GuideCatalog

#: The longest a usage line may be, in either language: it is one line in a small popover.
MAX_USAGE = 120

_ROOT = GuideCatalog.default_root()
_CATALOG = GuideCatalog(_ROOT)
#: Every Markdown page that ships, English and translations alike.
_PAGES = sorted(_ROOT.rglob("*.md"))
_TRANSLATIONS = [page for page in _PAGES if page.name.endswith(".vi.md")]

_FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)
_INLINE_CODE = re.compile(r"`[^`\n]*`")
#: ``[text](target)`` and ``![alt](target)``; the target stops at a space (an optional title).
_LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")


def _grid_plugins() -> list:
    import omnia.plugins  # noqa: F401 - the import is what runs every @register
    from omnia.core.registry import FEATURE_REGISTRY

    return [cls() for cls in FEATURE_REGISTRY.values() if not cls.always_on]


def _rel(page: Path) -> str:
    return page.relative_to(_ROOT).as_posix()


def _links(text: str) -> list[str]:
    """Every link and image target in ``text``, outside code."""
    prose = _INLINE_CODE.sub("", _FENCE.sub("", text))
    return _LINK.findall(prose)


def _headings(text: str) -> list[str]:
    """The ``## `` section headings of ``text``, outside code blocks."""
    return [
        line for line in _FENCE.sub("", text).splitlines() if line.startswith("## ")
    ]


class TestEveryPluginHasAGuide:
    @pytest.fixture(scope="class")
    def plugins(self) -> list:
        return _grid_plugins()

    def test_the_grid_has_plugins(self, plugins):
        # 10 cards: Grading Status and Display Interval left the grid for the Grading window
        # (ADR-035, ADR-041); the Sample Library has its own button and Conversation View is
        # one of its sample features (ADR-040).
        assert len(plugins) >= 10

    def test_every_card_has_a_one_line_usage_in_both_languages(self, plugins):
        for plugin in plugins:
            usage = plugin.usage
            assert isinstance(usage, Text), f"{plugin.id}: usage is not a Text pair"
            for half in (str(usage), usage.vi):
                assert half.strip(), f"{plugin.id}: empty usage"
                assert "\n" not in half, f"{plugin.id}: usage is more than one line"
                assert len(half) <= MAX_USAGE, f"{plugin.id}: {len(half)} chars"
                assert "**" not in half, f"{plugin.id}: usage is plain text"
            assert str(usage) != str(plugin.description), plugin.id
            assert usage.vi != getattr(plugin.description, "vi", None), plugin.id

    def test_every_guide_ships_in_english_and_vietnamese(self, plugins):
        for plugin in plugins:
            assert plugin.guide, f"{plugin.id}: no guide"
            document = _CATALOG.for_plugin(plugin.guide)
            assert document is not None, f"{plugin.id}: {plugin.guide} does not ship"
            assert document.languages == ("en", "vi"), plugin.id


class TestEverySampleFeatureHasAGuide:
    """A sample feature's Details (in the Sample Library) opens its guide, in both languages."""

    def test_each_one_ships_in_english_and_vietnamese(self):
        import omnia.plugins  # noqa: F401 - registers every sample feature
        from omnia.plugins.sample_library.features import SAMPLE_FEATURE_REGISTRY

        assert SAMPLE_FEATURE_REGISTRY
        for feature in SAMPLE_FEATURE_REGISTRY.values():
            document = _CATALOG.for_plugin(feature.guide)
            assert document is not None, f"{feature.id}: {feature.guide} does not ship"
            assert document.languages == ("en", "vi"), feature.id

    def test_the_sample_librarys_own_guide_ships_too(self):
        from omnia.plugins.sample_library import SampleLibraryPlugin

        document = _CATALOG.for_plugin(SampleLibraryPlugin.guide)
        assert document is not None and document.languages == ("en", "vi")


class TestShippedGuides:
    @pytest.mark.parametrize("page", _PAGES, ids=_rel)
    def test_every_relative_link_resolves_inside_the_root(self, page: Path):
        current = _CATALOG.document(_rel(page))
        assert current is not None, _rel(page)
        root = _ROOT.resolve()
        for href in _links(page.read_text(encoding="utf-8")):
            scheme = href.split(":", 1)[0].lower() if ":" in href else ""
            if scheme in EXTERNAL_SCHEMES or href.startswith("#"):
                continue
            path = href.split("#", 1)[0]
            if path.endswith(".md") or path.endswith("/"):
                link = _CATALOG.follow(current, href)
                assert link.document is not None, f"{_rel(page)}: {href} goes nowhere"
            else:
                target = (page.parent / path).resolve()
                assert root in target.parents, f"{_rel(page)}: {href} leaves the root"
                assert target.is_file(), f"{_rel(page)}: {href} is missing"

    @pytest.mark.parametrize("page", _TRANSLATIONS, ids=_rel)
    def test_a_translation_has_the_sections_of_its_english_page(self, page: Path):
        english = page.with_name(page.name.replace(".vi.md", ".md"))
        assert english.is_file(), f"{_rel(page)} has no English page"
        assert len(_headings(page.read_text(encoding="utf-8"))) == len(
            _headings(english.read_text(encoding="utf-8"))
        ), _rel(page)

    def test_every_translation_has_an_english_page(self):
        orphans = [
            _rel(page)
            for page in _TRANSLATIONS
            if not page.with_name(page.name.replace(".vi.md", ".md")).is_file()
        ]
        assert not orphans
