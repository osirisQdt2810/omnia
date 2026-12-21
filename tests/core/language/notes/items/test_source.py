"""One field whose items count, read by its rules (ItemSource)."""

from __future__ import annotations

from omnia.core.language.notes.items import ExtractionRule, ItemReader, ItemSource


class TestReadingOne:
    def test_a_full_table_reads_its_field_and_rules(self):
        source = ItemSource.of(
            {
                "field": " Synonyms ",
                "items": {"mode": "regex", "pattern": "[^;]+"},
                "answer_part": {"mode": "python", "code": "answer-0123456789abcdef"},
            }
        )

        assert source == ItemSource(
            "Synonyms",
            ExtractionRule("regex", pattern="[^;]+"),
            ExtractionRule("python", code="answer-0123456789abcdef"),
        )

    def test_rules_it_cannot_read_are_auto(self):
        source = ItemSource.of(
            {"field": "Synonyms", "items": {"mode": "magic"}, "answer_part": "x"}
        )

        assert source == ItemSource("Synonyms")

    def test_no_table_or_no_field_reads_as_none(self):
        assert ItemSource.of("Synonyms") is None
        assert ItemSource.of({"field": "  "}) is None
        assert ItemSource.of({"items": {"mode": "auto"}}) is None


class TestReadingAList:
    def test_unreadable_entries_are_skipped(self):
        sources = ItemSource.all_of(
            [{"field": "A"}, "junk", {"field": ""}, {"field": "B"}]
        )

        assert [source.field for source in sources] == ["A", "B"]

    def test_anything_but_a_list_reads_as_none(self):
        assert ItemSource.all_of(None) == ()
        assert ItemSource.all_of("A") == ()
        assert ItemSource.all_of({"field": "A"}) == ()


class TestStoring:
    def test_it_stores_the_shape_it_reads(self):
        stored = {
            "field": "Antonyms",
            "items": {"mode": "regex", "pattern": "\\w+"},
            "answer_part": {"mode": "auto"},
        }

        assert ItemSource.of(stored).stored() == stored


class TestReadingANote:
    def test_it_reads_its_fields_items_as_answers(self):
        source = ItemSource("Synonyms")

        items = source.read(ItemReader(), {"Synonyms": "tough; hardy", "Word": "x"})

        assert [item.answer for item in items] == ["tough", "hardy"]

    def test_a_note_without_the_field_has_none(self):
        assert ItemSource("Synonyms").read(ItemReader(), {"Word": "x"}) == ()
