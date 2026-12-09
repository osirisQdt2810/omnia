"""The bundled guides as passages: one per section, in every language, long ones cut."""

from __future__ import annotations

import os

import pytest

from omnia.core.intelligence.assistant.knowledge import GuideSource
from omnia.core.language.guides import GuideCatalog, GuideDocument, GuideSections
from tests.core.intelligence.assistant.corpus import write_guides


class TestPassages:
    def test_one_passage_per_section_per_language(self, tmp_path):
        passages = GuideSource(write_guides(tmp_path)).passages()
        auto_flip = [p for p in passages if p.ref.key == "auto-flip"]

        assert sorted((p.language, p.ref.section) for p in auto_flip) == [
            ("en", 0),
            ("en", 1),
            ("vi", 0),
            ("vi", 1),
        ]
        assert {p.ref.path for p in auto_flip} == {"auto-flip/README.md"}

    def test_a_section_index_is_the_tab_the_reader_opens(self, tmp_path):
        catalog = write_guides(tmp_path)
        passages = GuideSource(catalog).passages()
        watch = next(p for p in passages if p.ref.title == "Watch out")
        _title, sections = GuideSections.split(
            catalog.document("auto-flip/README.md").text_in("en")
        )

        assert sections[watch.ref.section].title == "Watch out"
        assert watch.ref.doc_title == "Auto Flip"
        assert watch.ref.label == "Auto Flip › Watch out"

    def test_a_long_section_is_cut_between_paragraphs_and_keeps_its_reference(self):
        paragraphs = [f"Paragraph {n} " + "word " * 100 for n in range(6)]
        document = GuideDocument(
            path="long/README.md",
            directory=None,  # type: ignore[arg-type]
            texts={"en": "# Long\n\n## Only\n\n" + "\n\n".join(paragraphs)},
        )

        passages = GuideSource.cut(document, kind="guide", key="long")

        assert len(passages) > 1
        assert {p.ref for p in passages} == {passages[0].ref}
        assert all(len(p.text) <= GuideSource.MAX_CHARS for p in passages)
        assert len({p.id for p in passages}) == len(passages)

    def test_a_term_s_parts_stay_in_one_passage(self):
        # A glossary tab: each term's explanation, picture and example are read together.
        term = (
            "### {name}\n\n**What it is**\n\n{name} means " + "this " * 40 + "\n\n"
            "![{name}](images/x.png)\n\n**Example**\n\nAn example of {name}."
        )
        text = "\n\n".join(term.format(name=f"Term{n}") for n in range(8))

        passages = GuideSource.paragraphs(text)

        assert len(passages) > 1
        assert all(len(p) <= GuideSource.MAX_CHARS for p in passages)
        for n in range(8):
            [holder] = [p for p in passages if f"### Term{n}\n" in p]
            assert f"An example of Term{n}." in holder and f"Term{n} means" in holder

    def test_a_term_too_long_for_one_passage_leads_each_piece_with_its_name(self):
        parts = [f"Part {n} " + "word " * 90 for n in range(6)]
        text = "### Long term\n\n" + "\n\n".join(parts)

        passages = GuideSource.paragraphs(text)

        assert len(passages) > 1
        assert all(p.startswith("### Long term\n\n") for p in passages)
        assert all(len(p) <= GuideSource.MAX_CHARS for p in passages)

    def test_a_term_whose_first_paragraph_is_too_long_keeps_its_name_on_it(self):
        text = "### Term\n\n" + "x" * 1500 + "\n\ntail"

        passages = GuideSource.paragraphs(text)

        # Never a passage of the heading alone: the over-long paragraph carries it.
        assert passages == ["### Term\n\n" + "x" * 1500, "### Term\n\ntail"]

    def test_a_link_to_a_glossary_term_is_read_as_its_words(self):
        text = (
            "# Typing\n\n## Watch out\n\n"
            "`Alt+[` does nothing. A [typing box](../glossary/README.md#typing-box) and "
            "[ô gõ](../glossary/README.vi.md#ô-gõ); a [card](#card) here.\n"
            "See [Grading Status](../grading-status/README.md).\n"
        )
        document = GuideDocument("t/README.md", None, {"en": text})  # type: ignore[arg-type]

        [passage] = GuideSource.cut(document, kind="guide", key="t")

        assert passage.text == (
            "`Alt+[` does nothing. A typing box and ô gõ; a card here.\n"
            # A link to another guide stays: the picker follows it (Grading order: see …).
            "See [Grading Status](../grading-status/README.md)."
        )

    def test_a_hidden_note_is_not_indexed(self):
        text = (
            "# Typing\n\n## How to use\n\n"
            "**Pass mark** (70% by default)<!-- setting: typed_accuracy.threshold --> grades.\n"
        )
        document = GuideDocument("t/README.md", None, {"en": text})  # type: ignore[arg-type]

        [passage] = GuideSource.cut(document, kind="guide", key="t")

        assert passage.text == "**Pass mark** (70% by default) grades."

    def test_a_sample_guides_link_to_a_glossary_term_is_read_as_its_words(self):
        text = (
            "# Vocabulary\n\n## How to use\n\n"
            "Each [card](../../guidance/glossary/README.md#card) is "
            "[measured](../../guidance/glossary/README.vi.md#điểm-đã-đo).\n"
        )
        document = GuideDocument("v/guide.md", None, {"en": text})  # type: ignore[arg-type]

        [passage] = GuideSource.cut(document, kind="sample", key="v")

        assert passage.text == "Each card is measured."

    def test_a_link_to_a_features_own_term_is_read_as_its_words(self):
        text = (
            "# Memory Stages\n\n## How to use\n\n"
            "A [stage](terms.md#stage), a [role](terms.vi.md#vai-trò), a "
            "[quiz score](../memory-stages/terms.md#quiz-score) and a "
            "[speaking card](../../guidance/voice-answer/terms.md#speaking-card); "
            "see [Set up](setup.md).\n"
        )
        document = GuideDocument("m/README.md", None, {"en": text})  # type: ignore[arg-type]

        [passage] = GuideSource.cut(document, kind="guide", key="m")

        assert passage.text == (
            "A stage, a role, a quiz score and a speaking card; see [Set up](setup.md)."
        )

    @pytest.mark.parametrize(
        "rel,key",
        [
            ("memory-stages/README.md", "memory-stages"),
            ("memory-stages/setup.md", "memory-stages"),
            ("memory-stages/terms.md", "glossary"),
            ("voice-answer/terms.vi.md", "glossary"),
            ("glossary/README.md", "glossary"),
            ("README.md", ""),
        ],
    )
    def test_a_features_terms_page_is_indexed_with_the_glossary(self, rel, key):
        # A question naming the feature is answered from its guide first; its terms, dense
        # with its words, are found among Omnia's terms.
        assert GuideSource.key_of(rel) == key

    def test_a_missing_root_has_no_passages(self, tmp_path):
        source = GuideSource(GuideCatalog(tmp_path / "missing"))

        assert source.passages() == []
        assert source.fingerprint() == "no-guides"


class TestFingerprint:
    def test_an_edit_changes_it_and_nothing_else_does(self, tmp_path):
        catalog = write_guides(tmp_path)
        source = GuideSource(catalog)
        before = source.fingerprint()

        assert source.fingerprint() == before
        page = tmp_path / "overdue-guard" / "README.md"
        page.write_text(
            page.read_text(encoding="utf-8") + "\nMore.\n", encoding="utf-8"
        )
        os.utime(page, ns=(1, 2))

        assert source.fingerprint() != before
