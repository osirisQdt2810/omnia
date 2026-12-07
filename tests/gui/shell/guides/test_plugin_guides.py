"""Every feature card says how to start, and its Details guide ships in English and Vietnamese.

Registry-wide, so a new plugin cannot land without its ``usage`` line and its guide: the card's
(i) popover shows ``usage`` under "How to use", and "Details →" opens ``docs/guidance/<guide>``
through :class:`~omnia.core.language.guides.catalog.GuideCatalog`. The guides themselves are read from the
repo's real ``docs/guidance`` (the folder the add-on ships as ``guidance/``), so a broken link or
a translation that dropped a section fails here rather than in the reader's window.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from omnia.core.language.guides import EXTERNAL_SCHEMES, GuideCatalog, GuideSections
from omnia.core.language.i18n import Text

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
    from omnia.core.registry import registered_features

    return [cls() for cls in registered_features().values()]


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
        from omnia.plugins.samples.sample_library.features import (
            SAMPLE_FEATURE_REGISTRY,
        )

        assert SAMPLE_FEATURE_REGISTRY
        for feature in SAMPLE_FEATURE_REGISTRY.values():
            document = _CATALOG.for_plugin(feature.guide)
            assert document is not None, f"{feature.id}: {feature.guide} does not ship"
            assert document.languages == ("en", "vi"), feature.id

    def test_the_sample_librarys_own_guide_ships_too(self):
        from omnia.plugins.samples.sample_library import SampleLibraryFacility

        document = _CATALOG.for_plugin(SampleLibraryFacility.guide)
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


#: Per language: the How-to-use section's heading, and the example's ``###`` inside it.
_USAGE_EXAMPLE = {"en": ("How to use", "Example"), "vi": ("Cách dùng", "Ví dụ")}
#: Every feature guide (one folder each), in each language it ships in.
_GUIDE_PAGES = [
    page
    for page in _PAGES
    if page.parent != _ROOT and page.name in ("README.md", "README.vi.md")
]


def _language(page: Path) -> str:
    return "vi" if page.name.endswith(".vi.md") else "en"


def _subheadings(markdown: str) -> list[str]:
    """The ``### `` headings of ``markdown``, outside code blocks, in order."""
    return [
        line[4:].strip()
        for line in _FENCE.sub("", markdown).splitlines()
        if line.startswith("### ")
    ]


def _has_example(page: Path) -> bool:
    _, example = _USAGE_EXAMPLE[_language(page)]
    return example in _subheadings(page.read_text(encoding="utf-8"))


class TestTheExampleSitsInHowToUse:
    """A guide's example is the last part of its How-to-use tab, never a tab of its own.

    The steps and the example that walks through them read together: one tab, the example
    closing it (each ``##`` is a tab, :class:`~omnia.gui.shell.guides.tabs.GuideTabs`).
    """

    def test_the_guides_are_found(self):
        assert len(_GUIDE_PAGES) >= 20

    @pytest.mark.parametrize("page", _GUIDE_PAGES, ids=_rel)
    def test_no_guide_has_an_example_tab(self, page: Path):
        _, example = _USAGE_EXAMPLE[_language(page)]
        _, sections = GuideSections.split(page.read_text(encoding="utf-8"))

        assert example not in [section.title for section in sections], _rel(page)

    @pytest.mark.parametrize("page", _GUIDE_PAGES, ids=_rel)
    def test_an_example_closes_the_how_to_use_tab(self, page: Path):
        usage, example = _USAGE_EXAMPLE[_language(page)]
        _, sections = GuideSections.split(page.read_text(encoding="utf-8"))
        tabs = {section.title: _subheadings(section.markdown) for section in sections}
        holding = [title for title, subs in tabs.items() if example in subs]

        if not holding:
            return  # this guide has no example
        assert holding == [usage], f"{_rel(page)}: the example is under {holding}"
        assert tabs[usage][-1] == example, f"{_rel(page)}: the example is not last"

    @pytest.mark.parametrize("page", _TRANSLATIONS, ids=_rel)
    def test_a_translation_has_an_example_where_its_english_page_does(self, page: Path):
        english = page.with_name(page.name.replace(".vi.md", ".md"))

        assert _has_example(page) == _has_example(english), _rel(page)


class TestTheGradingOrder:
    """Grading Status' guide holds the one full "who decides the grade" table.

    Every other guide links to it, so its numbering must be the ease pipeline's: the graders
    act by priority, and a later one wins.
    """

    @pytest.mark.parametrize("name", ["README.md", "README.vi.md"])
    def test_the_table_numbers_the_graders_as_the_pipeline_orders_them(self, name):
        from omnia.plugins.grading import overdue_guard, typed_accuracy
        from omnia.plugins.reviewing import voice_answer, word_mastery

        priorities = {
            "Typing Accuracy": typed_accuracy._PRIORITY,
            "Voice Answer": voice_answer._PRIORITY,
            "Memory Stages": word_mastery._PRIORITY,
            "Overdue Guard": overdue_guard._PRIORITY,
        }
        text = (_ROOT / "grading-status" / name).read_text(encoding="utf-8")
        steps = {
            match[1]: int(match[0])
            for match in re.findall(r"^\s*\| (\d) \| \*\*([^*]+)\*\* \|", text, re.M)
        }

        assert set(priorities) <= set(steps), steps
        by_step = sorted(priorities, key=steps.__getitem__)
        assert by_step == sorted(priorities, key=priorities.__getitem__)
