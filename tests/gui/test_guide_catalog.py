"""Tests for ``omnia.gui.guides.catalog``: reading guide pages and following their links.

Every tree is built under ``tmp_path``; one test also reads the repo's real ``docs/guidance``
through :meth:`GuideCatalog.default_root`, because a root that resolves to the wrong folder
reads as "this feature has no guide" on every card at once.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

from omnia.gui.guides.catalog import (
    DEFAULT_LANGUAGE,
    GUIDE_LANGUAGES,
    GuideCatalog,
    GuideDocument,
    GuideLanguage,
)


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A guidance tree: an index, two guides, one translated, one with a second page."""
    guidance = tmp_path / "guidance"
    _write(guidance / "README.md", "# Guides\n")
    _write(guidance / "typed-accuracy" / "README.md", "# Typing\n")
    _write(guidance / "typed-accuracy" / "README.vi.md", "# Gõ\n")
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


class TestLanguages:
    def test_english_is_offered_first_and_is_the_default(self):
        assert GUIDE_LANGUAGES[0][0] == DEFAULT_LANGUAGE == "en"
        assert [code for code, _label, _tip in GUIDE_LANGUAGES] == ["en", "vi"]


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
        doc = catalog.for_plugin("typed-accuracy")

        assert doc is not None
        assert doc.path == "typed-accuracy/README.md"
        assert doc.directory == (root / "typed-accuracy").resolve()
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
        assert catalog.has("typed-accuracy")

    def test_a_missing_guide(self, catalog):
        assert not catalog.has("auto-flip")

    def test_a_missing_root_has_nothing(self, tmp_path):
        catalog = GuideCatalog(tmp_path / "nowhere")

        assert not catalog.has("typed-accuracy")
        assert catalog.for_plugin("typed-accuracy") is None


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

        doc = GuideCatalog(link).for_plugin("typed-accuracy")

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
        doc = catalog.for_plugin("typed-accuracy")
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

    def test_a_fragment_is_dropped(self, catalog, page):
        link = catalog.follow(page, "../smart-notes/tools.md#batches")

        assert link.document is not None
        assert link.document.path == "smart-notes/tools.md"

    def test_a_folder_link_opens_its_readme(self, catalog, page):
        link = catalog.follow(page, "../smart-notes/")

        assert link.document is not None
        assert link.document.path == "smart-notes/README.md"

    def test_the_index_from_a_guide(self, catalog, page):
        link = catalog.follow(page, "../README.md")

        assert link.document is not None
        assert link.document.path == "README.md"

    def test_a_percent_encoded_name(self, catalog, page, root):
        _write(root / "typed-accuracy" / "two words.md", "# Two\n")

        link = catalog.follow(page, "two%20words.md")

        assert link.document is not None
        assert link.document.path == "typed-accuracy/two words.md"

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


class TestDefaultRoot:
    def test_the_checkout_reads_the_repo_guides(self):
        root = GuideCatalog.default_root()

        assert root.parts[-2:] == ("docs", "guidance")
        assert (root / GuideCatalog.INDEX).is_file()

    def test_a_deployed_guidance_folder_wins(self, tmp_path, monkeypatch):
        from omnia.gui.guides import catalog as module

        addon = tmp_path / "addons21" / "omnia"
        (addon / "guidance").mkdir(parents=True)
        monkeypatch.setattr(
            module, "__file__", str(addon / "gui" / "guides" / "catalog.py")
        )

        assert GuideCatalog.default_root() == addon / "guidance"


class _Repo:
    """The two config calls :class:`GuideLanguage` makes, recorded."""

    def __init__(self, sections: dict[str, dict[str, Any]] | None = None) -> None:
        self.sections = sections or {}
        self.writes: list[tuple[str, dict[str, Any]]] = []

    def raw_section(self, section: str) -> dict[str, Any]:
        return dict(self.sections.get(section, {}))

    def update_section(self, section: str, values: dict[str, Any]) -> None:
        self.writes.append((section, values))
        self.sections.setdefault(section, {}).update(values)


class TestGuideLanguage:
    def test_english_when_nothing_is_stored(self):
        assert GuideLanguage(_Repo()).get() == "en"

    def test_the_stored_choice(self):
        assert GuideLanguage(_Repo({"guides": {"language": "vi"}})).get() == "vi"

    @pytest.mark.parametrize("stored", ["fr", "", 3, None, ["vi"]])
    def test_a_stored_value_not_offered_reads_as_english(self, stored):
        assert GuideLanguage(_Repo({"guides": {"language": stored}})).get() == "en"

    def test_set_writes_the_guides_section(self):
        repo = _Repo({"guides": {"other": 1}})

        GuideLanguage(repo).set("vi")

        assert repo.writes == [("guides", {"language": "vi"})]
        assert repo.sections["guides"] == {"other": 1, "language": "vi"}

    def test_set_to_the_stored_value_does_not_write(self):
        repo = _Repo({"guides": {"language": "vi"}})

        GuideLanguage(repo).set("vi")

        assert repo.writes == []

    def test_set_rewrites_an_unreadable_stored_value(self):
        repo = _Repo({"guides": {"language": "xx"}})

        GuideLanguage(repo).set("en")

        assert repo.writes == [("guides", {"language": "en"})]

    def test_an_unoffered_language_is_refused(self):
        repo = _Repo()

        with pytest.raises(ValueError):
            GuideLanguage(repo).set("fr")
        assert repo.writes == []

    def test_it_is_not_the_sample_librarys_key(self):
        repo = _Repo({"sample_library": {"guide_language": "vi"}})

        assert GuideLanguage(repo).get() == "en"
