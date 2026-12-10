"""Tests for ``omnia.core.language.guides.catalog``: reading guide pages and following their links.

Every tree is built under ``tmp_path``; one test also reads the repo's real ``docs/guidance``
through :meth:`GuideCatalog.default_root`, because a root that resolves to the wrong folder
reads as "this feature has no guide" on every card at once.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from omnia.core.language.guides import GuideCatalog, GuideDocument


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A guidance tree: an index, two guides, one translated, one with a second page."""
    guidance = tmp_path / "guidance"
    _write(guidance / "README.md", "# Guides\n")
    _write(guidance / "answer-grading" / "README.md", "# Typing\n")
    _write(guidance / "answer-grading" / "README.vi.md", "# Gõ\n")
    _write(guidance / "smart-notes" / "README.md", "# Smart Notes\n")
    _write(guidance / "smart-notes" / "tools.md", "# Tools\n")
    _write(guidance / "smart-notes" / "tools.vi.md", "# Công cụ\n")
    _write(tmp_path / "secret.md", "# Outside\n")
    return guidance


@pytest.fixture
def catalog(root: Path) -> GuideCatalog:
    return GuideCatalog(root)


def _symlink(link: Path, target: Path) -> None:
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("this platform refuses symlinks without privilege")


class TestGuideDocument:
    def test_text_in_a_language_it_has(self):
        doc = GuideDocument("a/README.md", Path("."), {"en": "E", "vi": "V"})

        assert doc.text_in("vi") == "V"

    def test_text_in_a_missing_language_falls_back_to_english(self):
        doc = GuideDocument("a/README.md", Path("."), {"en": "E"})

        assert doc.text_in("vi") == "E"

    def test_languages_follow_the_offered_order(self):
        doc = GuideDocument("a/README.md", Path("."), {"vi": "V", "en": "E"})

        assert doc.languages == ("en", "vi")


class TestForPlugin:
    def test_reads_the_guide_with_its_translation(self, catalog, root):
        doc = catalog.for_plugin("answer-grading")

        assert doc is not None
        assert doc.path == "answer-grading/README.md"
        assert doc.directory == (root / "answer-grading").resolve()
        assert doc.texts == {"en": "# Typing\n", "vi": "# Gõ\n"}

    def test_an_untranslated_guide_has_english_only(self, catalog):
        doc = catalog.for_plugin("smart-notes")

        assert doc is not None
        assert doc.languages == ("en",)

    def test_an_unknown_guide_is_none(self, catalog):
        assert catalog.for_plugin("no-such-guide") is None

    @pytest.mark.parametrize(
        "slug", ["", "..", "../x", "a/b", "Typed-Accuracy", "-x", "a b", "a.md"]
    )
    def test_a_slug_that_is_not_one_folder_name_is_refused(self, catalog, slug):
        assert catalog.for_plugin(slug) is None
        assert not catalog.has(slug)

    def test_a_folder_without_an_english_readme_is_no_guide(self, catalog, root):
        _write(root / "only-vi" / "README.vi.md", "# Chỉ có tiếng Việt\n")

        assert catalog.for_plugin("only-vi") is None
        assert not catalog.has("only-vi")


class TestHas:
    def test_a_shipped_guide(self, catalog):
        assert catalog.has("answer-grading")

    def test_a_missing_guide(self, catalog):
        assert not catalog.has("auto-flip")

    def test_a_missing_root_has_nothing(self, tmp_path):
        catalog = GuideCatalog(tmp_path / "nowhere")

        assert not catalog.has("answer-grading")
        assert catalog.for_plugin("answer-grading") is None


class TestDocument:
    def test_a_translation_name_opens_the_english_page_with_all_languages(
        self, catalog
    ):
        doc = catalog.document("smart-notes/tools.vi.md")

        assert doc is not None
        assert doc.path == "smart-notes/tools.md"
        assert doc.texts == {"en": "# Tools\n", "vi": "# Công cụ\n"}

    def test_the_index(self, catalog):
        doc = catalog.document(GuideCatalog.INDEX)

        assert doc is not None
        assert doc.path == "README.md"

    @pytest.mark.parametrize(
        "path",
        ["../secret.md", "smart-notes/../../secret.md", "/etc/passwd.md"],
    )
    def test_a_path_leaving_the_root_is_refused(self, catalog, path):
        assert catalog.document(path) is None

    def test_a_page_that_is_not_markdown_is_refused(self, catalog, root):
        _write(root / "smart-notes" / "tool.py", "print('hi')\n")

        assert catalog.document("smart-notes/tool.py") is None

    def test_a_missing_page_is_none(self, catalog):
        assert catalog.document("smart-notes/nope.md") is None

    def test_a_symlink_out_of_the_root_is_refused(self, catalog, root, tmp_path):
        _symlink(root / "escape.md", tmp_path / "secret.md")

        assert catalog.document("escape.md") is None

    def test_a_symlinked_translation_out_of_the_root_is_dropped(
        self, catalog, root, tmp_path
    ):
        _symlink(root / "smart-notes" / "README.vi.md", tmp_path / "secret.md")

        doc = catalog.document("smart-notes/README.md")

        assert doc is not None
        assert doc.languages == ("en",)

    def test_a_root_reached_through_a_symlink_still_reads(self, root, tmp_path):
        # A dev install links `guidance` to the repo's docs/guidance.
        link = tmp_path / "linked-guidance"
        _symlink(link, root)

        doc = GuideCatalog(link).for_plugin("answer-grading")

        assert doc is not None
        assert doc.languages == ("en", "vi")

    def test_an_unreadable_translation_is_left_out(self, catalog, root):
        (root / "smart-notes" / "README.vi.md").write_bytes(b"\xff\xfe\xfa")

        doc = catalog.document("smart-notes/README.md")

        assert doc is not None
        assert doc.languages == ("en",)


class TestFollow:
    @pytest.fixture
    def page(self, catalog) -> GuideDocument:
        doc = catalog.for_plugin("answer-grading")
        assert doc is not None
        return doc

    @pytest.mark.parametrize(
        "href",
        ["https://ankiweb.net/x", "http://example.com", "mailto:someone@example.com"],
    )
    def test_web_links_leave_for_the_browser(self, catalog, page, href):
        link = catalog.follow(page, href)

        assert link.external == href
        assert link.document is None

    def test_a_relative_page_in_another_guide(self, catalog, page):
        link = catalog.follow(page, "../smart-notes/tools.md")

        assert link.external == ""
        assert link.document is not None
        assert link.document.path == "smart-notes/tools.md"

    def test_an_anchor_with_no_such_heading_opens_the_page_at_its_top(
        self, catalog, page
    ):
        link = catalog.follow(page, "../smart-notes/tools.md#batches")

        assert link.document is not None
        assert link.document.path == "smart-notes/tools.md"
        assert (link.section, link.heading) == (0, -1)

    def test_a_folder_link_opens_its_readme(self, catalog, page):
        link = catalog.follow(page, "../smart-notes/")

        assert link.document is not None
        assert link.document.path == "smart-notes/README.md"

    def test_the_index_from_a_guide(self, catalog, page):
        link = catalog.follow(page, "../README.md")

        assert link.document is not None
        assert link.document.path == "README.md"

    def test_a_percent_encoded_name(self, catalog, page, root):
        _write(root / "answer-grading" / "two words.md", "# Two\n")

        link = catalog.follow(page, "two%20words.md")

        assert link.document is not None
        assert link.document.path == "answer-grading/two words.md"

    @pytest.mark.parametrize(
        "href",
        [
            "/etc/passwd.md",
            "file:///etc/passwd",
            "javascript:alert(1)",
            "data:text/html,hi",
            "C:/Windows/x.md",
            "//evil.example/x.md",
            "../../secret.md",
            "../../../secret.md",
            "#only-a-fragment",
            "",
            "../smart-notes/tool.py",
            "../smart-notes/nope.md",
        ],
    )
    def test_everything_else_goes_nowhere(self, catalog, page, href):
        link = catalog.follow(page, href)

        assert link.external == ""
        assert link.document is None


class TestFollowBeside:
    """A sample's study guide sits in ``samples/`` beside the root, and links into it."""

    @pytest.mark.parametrize(
        ("href", "path"),
        [
            ("../../guidance/answer-grading/README.md", "answer-grading/README.md"),
            ("../../guidance/smart-notes/", "smart-notes/README.md"),
            ("../../guidance/smart-notes/tools.vi.md", "smart-notes/tools.md"),
        ],
    )
    def test_a_guide_page_by_its_path_on_disk(self, catalog, href, path):
        link = catalog.follow_beside("samples", "vocab/guide.md", href)

        assert link.document is not None
        assert link.document.path == path

    def test_an_anchor_lands_on_its_heading(self, catalog, root):
        _write(
            root / "glossary" / "README.md", "# Terms\n\n## Anki\n\n### Card\n\nOne.\n"
        )

        link = catalog.follow_beside(
            "samples", "vocab/guide.md", "../../guidance/glossary/README.md#card"
        )

        assert link.document is not None
        assert (link.section, link.heading) == (0, 0)

    def test_a_web_link_leaves_for_the_browser(self, catalog):
        link = catalog.follow_beside("samples", "vocab/guide.md", "https://ankiweb.net")

        assert link.external == "https://ankiweb.net"

    @pytest.mark.parametrize(
        "href",
        [
            "../../secret.md",
            "../other/guide.md",
            "../../guidance/../secret.md",
            "../../guidance/",
            "../../guidance/answer-grading/nope.md",
            "#a-heading",
            "",
            "file:///etc/passwd",
        ],
    )
    def test_anything_else_goes_nowhere(self, catalog, href):
        link = catalog.follow_beside("samples", "vocab/guide.md", href)

        assert link.external == "" and link.document is None


class TestDefaultRoot:
    def test_the_checkout_reads_the_repo_guides(self):
        root = GuideCatalog.default_root()

        assert root.parts[-2:] == ("docs", "guidance")
        assert (root / GuideCatalog.INDEX).is_file()

    def test_a_deployed_guidance_folder_wins(self, deployed_addon):
        (deployed_addon / "guidance").mkdir()
        (deployed_addon.parents[1] / "docs" / "guidance").mkdir(parents=True)

        assert GuideCatalog.default_root() == deployed_addon / "guidance"


class TestAPagesImages:
    """An image is read under a link's rule: relative to its page, inside the root, an image."""

    @pytest.fixture
    def page(self, root: Path, catalog: GuideCatalog) -> GuideDocument:
        (root / "smart-notes" / "images").mkdir()
        (root / "smart-notes" / "images" / "pane.png").write_bytes(b"\x89PNG")
        (root / "smart-notes" / "notes.txt").write_text("not an image")
        (root / "pane.png").write_bytes(b"\x89PNG")
        return catalog.for_plugin("smart-notes")

    def test_an_image_beside_the_page_is_found(self, catalog, root, page):
        assert (
            catalog.image(page, "images/pane.png")
            == (root / "smart-notes" / "images" / "pane.png").resolve()
        )

    def test_a_shared_image_one_folder_up_is_still_inside(self, catalog, page):
        assert catalog.image(page, "../pane.png") is not None

    @pytest.mark.parametrize(
        "source",
        [
            "images/missing.png",
            "notes.txt",
            "../../secret.md",
            "/etc/passwd",
            "https://example.com/x.png",
            "file:///tmp/x.png",
            "",
        ],
    )
    def test_anything_else_is_refused(self, catalog, page, source):
        assert catalog.image(page, source) is None


class TestAPicturesDarkSibling:
    """In the dark theme a picture is drawn as its ``.dark`` sibling, under the same rule."""

    @pytest.fixture
    def page(self, root: Path, catalog: GuideCatalog) -> GuideDocument:
        images = root / "smart-notes" / "images"
        images.mkdir()
        for name in ("01-pane.png", "01-pane.dark.png", "01-pane.vi.png", "02-row.png"):
            (images / name).write_bytes(b"\x89PNG")
        (images / "01-pane.vi.dark.png").write_bytes(b"\x89PNG")
        return catalog.for_plugin("smart-notes")

    @pytest.mark.parametrize(
        ("source", "sibling"),
        [
            ("images/01-pane.png", "01-pane.dark.png"),
            ("images/01-pane.vi.png", "01-pane.vi.dark.png"),
        ],
    )
    def test_the_sibling_beside_a_picture_is_found(
        self, catalog, page, source, sibling
    ):
        found = catalog.dark_variant(page, source)

        assert found is not None and found.name == sibling

    @pytest.mark.parametrize(
        "source",
        ["images/02-row.png", "images/01-pane.dark.png", "../../secret.md", "README"],
    )
    def test_a_picture_without_one_has_none(self, catalog, page, source):
        assert catalog.dark_variant(page, source) is None


class TestFollowToAHeading:
    """A link to a glossary term opens the glossary on the term's tab, at the term."""

    @pytest.fixture
    def glossary(self, root: Path) -> Path:
        _write(
            root / "glossary" / "README.md",
            "# Terms\n\n## Anki · Notes and cards\n\n### Note type\n\nA kind.\n\n"
            "### Typing box\n\nA box.\n\n## Omnia · Grading\n\n### Measured grade\n\nX.\n",
        )
        _write(
            root / "glossary" / "README.vi.md",
            "# Thuật ngữ\n\n## Anki · Note và thẻ\n\n### Note type\n\nMột loại.\n\n"
            "### Ô gõ\n\nMột ô.\n\n## Omnia · Chấm điểm\n\n### Điểm đo được\n\nX.\n",
        )
        return root / "glossary"

    @pytest.fixture
    def page(self, catalog) -> GuideDocument:
        return catalog.for_plugin("answer-grading")

    def test_an_english_link_lands_on_the_terms_tab_and_heading(
        self, catalog, page, glossary
    ):
        link = catalog.follow(page, "../glossary/README.md#typing-box")

        assert link.document is not None
        assert link.document.path == "glossary/README.md"
        assert (link.section, link.heading) == (0, 1)

    def test_a_vietnamese_link_is_read_against_the_vietnamese_page(
        self, catalog, page, glossary
    ):
        link = catalog.follow(page, "../glossary/README.vi.md#điểm-đo-được")

        assert link.document is not None
        assert (link.section, link.heading) == (1, 0)

    def test_a_percent_encoded_anchor(self, catalog, page, glossary):
        link = catalog.follow(page, "../glossary/README.vi.md#%C3%B4-g%C3%B5")

        assert (link.section, link.heading) == (0, 1)

    def test_an_anchor_on_the_same_page(self, catalog, glossary):
        current = catalog.for_plugin("glossary")

        link = catalog.follow(current, "#measured-grade")

        assert link.document is not None
        assert link.document.path == "glossary/README.md"
        assert (link.section, link.heading) == (1, 0)

    def test_a_tab_by_its_own_anchor(self, catalog, page, glossary):
        link = catalog.follow(page, "../glossary/README.md#omnia--grading")

        assert (link.section, link.heading) == (1, -1)
