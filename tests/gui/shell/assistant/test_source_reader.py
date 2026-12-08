"""A cited section opened in the reader on its tab; its links; where its pane is."""

from __future__ import annotations

import pytest

from omnia.core.language.guides import GuideCatalog, GuideDocument, TitledGuide
from omnia.gui.shell.assistant import SourceReader

_EN = (
    "# Auto Flip\n\n## What it does\n\nFlips.\n\n## Watch out\n\n"
    "The timer. See [Sync](../sync/README.md) and [web](https://x.example).\n"
)
_VI_SAME = "# Auto Flip\n\n## Tác dụng\n\nLật.\n\n## Lưu ý\n\nBộ đếm.\n"
_VI_OTHER = "# Auto Flip\n\n## Tác dụng\n\nLật.\n"


class _AutoFlip:
    guide = "auto-flip"


class _Shelf:
    def __init__(self, directory) -> None:
        self.directory = directory

    def guides(self):
        text = "# V\n\n## A\n\nx\n\n## B\n\ny\n"
        document = GuideDocument("vocab/guide.md", self.directory, {"en": text})
        return [TitledGuide("vocab", "Vocab", document)]


@pytest.fixture
def reader(tmp_path) -> SourceReader:
    (tmp_path / "g" / "auto-flip").mkdir(parents=True)
    (tmp_path / "g" / "auto-flip" / "README.md").write_text(_EN, encoding="utf-8")
    (tmp_path / "g" / "auto-flip" / "README.vi.md").write_text(
        _VI_SAME, encoding="utf-8"
    )
    (tmp_path / "g" / "sync").mkdir()
    (tmp_path / "g" / "sync" / "README.md").write_text(
        "# Sync\n\nCopy.\n", encoding="utf-8"
    )
    (tmp_path / "s" / "vocab").mkdir(parents=True)
    shelf = _Shelf(tmp_path / "s" / "vocab")
    return SourceReader(
        GuideCatalog(tmp_path / "g"),
        lambda name: shelf if name == "sample_library.guides" else None,
        {"auto_flip": _AutoFlip},
    )


def _ref(section=1, kind="guide", key="auto-flip", path="auto-flip/README.md"):
    return {"kind": kind, "key": key, "path": path, "section": section}


class TestPayload:
    def test_it_opens_on_the_cited_tab_in_the_ui_language(self, reader):
        page = reader.payload(_ref(1), "vi", "en")

        assert page["initialTab"] == 1
        assert [tab["title"] for tab in page["tabs"]] == ["Tác dụng", "Lưu ý"]
        assert page["pane"] is True and page["fallback"] is False

    def test_a_translation_with_other_sections_opens_in_the_passages_language(
        self, reader, tmp_path
    ):
        (tmp_path / "g" / "auto-flip" / "README.vi.md").write_text(
            _VI_OTHER, encoding="utf-8"
        )

        page = reader.payload(_ref(1), "vi", "en")

        assert [tab["title"] for tab in page["tabs"]] == ["What it does", "Watch out"]
        assert page["initialTab"] == 1 and page["fallback"] is True

    def test_a_section_out_of_range_opens_the_first_tab(self, reader):
        assert reader.payload(_ref(9), "en")["initialTab"] == 0

    def test_a_sample_guide_comes_through_the_capability(self, reader):
        page = reader.payload(_ref(1, "sample", "vocab", "vocab/guide.md"), "en")

        assert [tab["title"] for tab in page["tabs"]] == ["A", "B"]
        assert page["initialTab"] == 1 and page["pane"] is True

    def test_a_page_that_is_gone_is_nothing(self, reader):
        assert reader.payload(_ref(0, path="gone/README.md"), "en") == {}
        assert reader.payload(_ref(0, "facts", "", ""), "en") == {}


class TestLinks:
    def test_a_guide_link_opens_that_page(self, reader):
        page = reader.follow(_ref(1), "../sync/README.md", "en")

        assert page["path"] == "sync/README.md" and page["key"] == "sync"
        assert page["initialTab"] == 0

    def test_a_link_to_a_term_opens_on_its_tab_at_the_term(self, reader, tmp_path):
        (tmp_path / "g" / "glossary").mkdir()
        (tmp_path / "g" / "glossary" / "README.md").write_text(
            "# Terms\n\n## Anki · Notes and cards\n\n### Field\n\nx\n\n"
            "## Omnia · Grading\n\n### Coverage\n\ny\n\n### Measured grade\n\nz\n",
            encoding="utf-8",
        )

        page = reader.follow(_ref(1), "../glossary/README.md#measured-grade", "en")

        assert page["path"] == "glossary/README.md" and page["key"] == "glossary"
        assert (page["initialTab"], page["anchor"]) == (1, "measured-grade")

    def test_a_web_link_is_for_the_browser(self, reader):
        assert reader.follow(_ref(1), "https://x.example", "en") == {
            "external": "https://x.example"
        }

    def test_a_link_out_of_the_guides_goes_nowhere(self, reader):
        assert reader.follow(_ref(1), "../../etc/passwd.md", "en") == {}


class TestItsPane:
    def test_a_feature_guide_goes_to_its_feature(self, reader):
        assert reader.pane("guide", "auto-flip") == ("plugin", "auto_flip")

    def test_omnias_own_guides_go_to_their_panes(self, reader):
        assert reader.pane("guide", "sync") == ("omnia:sync", "")
        assert reader.pane("guide", "ai-settings") == ("settings:AI", "")
        assert reader.pane("sample", "vocab") == ("sample:vocab", "")

    def test_a_guide_of_no_pane_has_none(self, reader):
        assert reader.pane("guide", "local-server") is None
        assert reader.pane("facts", "") is None
