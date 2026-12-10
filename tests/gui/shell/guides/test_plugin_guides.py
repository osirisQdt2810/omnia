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
        from omnia.plugins.grading import answer_grading, overdue_guard
        from omnia.plugins.reviewing import voice_answer

        # Memory Stages grades nothing (ADR-094): it is not in the order.
        priorities = {
            "Answer Grading": answer_grading._PRIORITY,
            "Voice Answer": voice_answer._PRIORITY,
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


_GLOSSARY = _ROOT / "glossary"
#: Every link to a heading of another page (``page.md#anchor``), outside code.
_ANCHORED = [
    (page, href)
    for page in _PAGES
    for href in _links(page.read_text(encoding="utf-8"))
    if "#" in href and ":" not in href.split("#", 1)[0]
]


def _terms(text: str) -> list[list[str]]:
    """The glossary's terms (its ``###`` headings), per topic (its ``##`` tabs)."""
    _title, sections = GuideSections.split(text)
    return [GuideSections.headings(section.markdown) for section in sections]


class TestTheGlossary:
    """One shared glossary: a tab per topic, a heading per term, reached from every guide."""

    @pytest.mark.parametrize("name", ["README.md", "README.vi.md"])
    def test_every_topic_is_a_tab_named_by_its_origin(self, name):
        _title, sections = GuideSections.split(
            (_GLOSSARY / name).read_text(encoding="utf-8")
        )

        assert len(sections) >= 4
        assert all(s.title.startswith(("Anki · ", "Omnia · ")) for s in sections)
        assert all(GuideSections.headings(s.markdown) for s in sections)

    def test_the_translation_has_the_same_terms_in_the_same_places(self):
        english = _terms((_GLOSSARY / "README.md").read_text(encoding="utf-8"))
        vietnamese = _terms((_GLOSSARY / "README.vi.md").read_text(encoding="utf-8"))

        assert [len(topic) for topic in vietnamese] == [len(t) for t in english]

    def test_it_ships_and_is_listed_with_the_guides(self):
        assert _CATALOG.has("glossary")
        assert _CATALOG.for_plugin("glossary").languages == ("en", "vi")
        index = (_ROOT / "README.md").read_text(encoding="utf-8")
        assert "(glossary/README.md)" in index

    def test_every_guide_links_to_it(self):
        guides = sorted({page.parent.name for page in _GUIDE_PAGES} - {"glossary"})
        unlinked = [
            slug
            for slug in guides
            for name in ("README.md", "README.vi.md")
            if "glossary/README"
            not in (_ROOT / slug / name).read_text(encoding="utf-8")
        ]

        assert not unlinked, unlinked

    @pytest.mark.parametrize(
        "page,href", _ANCHORED, ids=[f"{_rel(p)}->{h}" for p, h in _ANCHORED]
    )
    def test_every_anchor_names_a_heading_of_its_page(self, page, href):
        current = _CATALOG.document(_rel(page))
        link = _CATALOG.follow(current, href)
        anchor = href.split("#", 1)[1]
        target = link.document

        assert target is not None, f"{_rel(page)}: {href} goes nowhere"
        found = [
            GuideSections.find(target.texts[language], anchor)
            for language in target.languages
        ]
        assert any(found), f"{_rel(page)}: {href} names no heading"
        assert (link.section, link.heading) in found

    def test_a_term_linked_from_another_guide_opens_on_its_tab_at_the_term(self):
        from omnia.gui.shell.guides.tabs import GuideTabs

        grading = _CATALOG.for_plugin("grading-status")
        for href, language in (
            ("../glossary/README.md#measured-grade", "en"),
            ("../glossary/README.vi.md#điểm-đã-đo", "vi"),
        ):
            link = _CATALOG.follow(grading, href)
            guide = GuideTabs(_CATALOG, link.document, dark=False).payload(
                language, section=link.section, heading=link.heading
            )

            tab = guide["tabs"][guide["initialTab"]]
            assert tab["title"] in ("Omnia · Grading", "Omnia · Chấm điểm")
            assert f'data-anchor="{guide["anchor"]}"' in tab["html"]
            assert guide["anchor"] == href.split("#", 1)[1]


#: Every page of terms, in each language: the shared glossary, and each feature's own terms page.
_TERM_PAGES = sorted(
    [
        *_GLOSSARY.glob("README*.md"),
        *_ROOT.glob("*/terms.md"),
        *_ROOT.glob("*/terms.vi.md"),
    ]
)
#: The two blocks every term has, by the language of its page.
_BLOCKS = {"en": ("**What it is**", "**Example**"), "vi": ("**Là gì**", "**Ví dụ**")}
#: A link to a term: a heading of the glossary or of a feature's terms page.
_TERM_HREF = re.compile(
    r"(?:^|/)(?:glossary/README|[a-z0-9-]+/terms|terms)(?:\.vi)?\.md#"
)


def _entries(page: Path) -> list[str]:
    """Each ``###`` term of a terms page, its heading first."""
    _title, sections = GuideSections.split(page.read_text(encoding="utf-8"))
    return [
        entry
        for section in sections
        for entry in ("\n" + section.markdown).split("\n### ")[1:]
    ]


class TestEveryTerm:
    """Every term, shared or one feature's, reads the same way and is found whole."""

    def test_the_feature_terms_pages_are_found(self):
        features = {page.parent.name for page in _TERM_PAGES} - {"glossary"}

        assert {"memory-stages", "overdue-guard", "voice-answer"} <= features

    @pytest.mark.parametrize("page", _TERM_PAGES, ids=_rel)
    def test_every_term_says_what_it_is_then_an_example(self, page: Path):
        what, example = _BLOCKS[_language(page)]
        entries = _entries(page)

        shapeless = [
            entry.split("\n", 1)[0]
            for entry in entries
            if what not in entry
            or example not in entry
            or entry.index(what) > entry.index(example)
        ]
        assert entries and not shapeless, shapeless

    @pytest.mark.parametrize("page", _TERM_PAGES, ids=_rel)
    def test_every_term_is_one_passage_for_the_assistant(self, page: Path):
        from omnia.core.intelligence.assistant.knowledge.sources.guides import (
            GuideSource,
        )

        document = _CATALOG.document(_rel(page))
        language = _language(page)
        passages = [
            p
            for p in GuideSource.cut(document, kind="guide", key=page.parent.name)
            if p.language == language
        ]
        # A term cut in two would be found without half of what it explains.
        heads = [
            p.text.split("\n", 1)[0] for p in passages if p.text.startswith("### ")
        ]
        cut = sorted({head for head in heads if heads.count(head) > 1})
        assert not cut, cut

    def test_a_term_has_one_home(self):
        homes: dict[str, list[str]] = {}
        for page in _TERM_PAGES:
            if _language(page) == "en":
                for entry in _entries(page):
                    slug = GuideSections.slug(entry.split("\n", 1)[0])
                    homes.setdefault(slug, []).append(_rel(page))

        assert not {slug: at for slug, at in homes.items() if len(at) > 1}

    @pytest.mark.parametrize(
        "page", [p for p in _TERM_PAGES if p.parent != _GLOSSARY], ids=_rel
    )
    def test_a_features_terms_page_is_linked_from_its_guide(self, page: Path):
        guide = page.with_name(
            "README.vi.md" if _language(page) == "vi" else "README.md"
        )

        assert f"]({page.name})" in guide.read_text(encoding="utf-8"), _rel(page)

    @pytest.mark.parametrize(
        "page", [p for p in _TERM_PAGES if p.parent != _GLOSSARY], ids=_rel
    )
    def test_a_features_translation_has_its_terms_in_the_same_places(self, page):
        if _language(page) == "vi":
            return
        english = _terms(page.read_text(encoding="utf-8"))
        vietnamese = _terms(page.with_name("terms.vi.md").read_text(encoding="utf-8"))

        assert [len(tab) for tab in vietnamese] == [len(tab) for tab in english]


_SAMPLES = _ROOT.parent / "samples"
#: Every link a sample's study guide makes to a term, outside code.
_SAMPLE_TERMS = [
    (page, href)
    for page in sorted(_SAMPLES.glob("*/guide*.md"))
    for href in _links(page.read_text(encoding="utf-8"))
    if _TERM_HREF.search(href)
]


class TestEveryTermLinkResolves:
    """A link to a term, from any guide, a sample's study guide included, opens on its heading.

    The guides' own anchors are checked by ``test_every_anchor_names_a_heading_of_its_page``;
    Memory Stages' settings help by its own test (``test_book``).
    """

    def test_the_guides_and_the_samples_link_to_terms(self):
        guide_terms = [href for _page, href in _ANCHORED if _TERM_HREF.search(href)]

        assert guide_terms and _SAMPLE_TERMS

    @pytest.mark.parametrize(
        "page,href",
        _SAMPLE_TERMS,
        ids=[f"{p.parent.name}/{p.name}->{h}" for p, h in _SAMPLE_TERMS],
    )
    def test_a_sample_guides_term_link_opens_on_its_heading(self, page, href):
        link = _CATALOG.follow_beside(
            _SAMPLES.name, f"{page.parent.name}/{page.name}", href
        )

        assert link.document is not None, href
        assert link.heading >= 0, href
