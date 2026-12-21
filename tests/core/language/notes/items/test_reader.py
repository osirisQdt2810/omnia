"""A target's items in a note: split, their answer parts picked, their clips matched."""

from __future__ import annotations

import logging

from omnia.core.language.notes.items import (
    ExtractionRule,
    Item,
    ItemReader,
)
from omnia.core.language.notes.items.custom_rules import (
    ITEMS,
    CodeLoader,
    CodeStore,
)

_AUTO = ExtractionRule()
_RAISES = """
from omnia.core.language.notes.items.splitting.splitter import ItemSplitter


class Broken(ItemSplitter):
    def split(self, field: str) -> list[str]:
        raise ValueError("no")
"""


class TestItems:
    def test_split_picked_and_matched(self):
        items = ItemReader().items(
            "bounce back (informal): to recover; rally",
            _AUTO,
            _AUTO,
            "[sound:bounce_back.mp3]",
        )
        assert items == (
            Item(
                "bounce back (informal): to recover", "bounce back", "bounce_back.mp3"
            ),
            Item("rally", "rally", ""),
        )

    def test_repeats_and_empty_answer_parts_go(self):
        assert ItemReader().items("rally; (v) rally; (v)", _AUTO, _AUTO) == (
            Item("rally", "rally", ""),
        )

    def test_an_empty_field_has_none(self):
        assert ItemReader().items("<br>", _AUTO, _AUTO) == ()

    def test_regex_rules(self):
        items = ItemReader().items(
            "[tough] [hardy]",
            ExtractionRule("regex", pattern=r"\[(\w+)\]"),
            ExtractionRule("regex", pattern=r"^(\w)"),
        )
        assert [i.answer for i in items] == ["t", "h"]


class TestACustomRuleThatFails:
    def test_reads_the_auto_way_and_is_logged_once(self, tmp_path, caplog):
        store = CodeStore(tmp_path)
        rule = ExtractionRule("python", code=store.write(ITEMS, _RAISES))
        reader = ItemReader(CodeLoader(store))
        with caplog.at_level(logging.ERROR):
            first = reader.items("tough, hardy", rule, _AUTO)
            second = reader.items("strong, firm", rule, _AUTO)
        assert [i.answer for i in first] == ["tough", "hardy"]
        assert [i.answer for i in second] == ["strong", "firm"]
        assert reader.failed(rule)
        logged = [
            r for r in caplog.records if "custom python rule failed" in r.getMessage()
        ]
        assert len(logged) == 1

    def test_a_bad_pattern_reads_the_auto_way(self):
        rule = ExtractionRule("regex", pattern="(")
        assert [i.answer for i in ItemReader().items("a, b", rule, _AUTO)] == ["a", "b"]

    def test_a_rule_not_on_this_computer_reads_the_auto_way(self, tmp_path):
        rule = ExtractionRule("python", code="items-0000000000000000")
        reader = ItemReader(CodeLoader(CodeStore(tmp_path)))
        assert [i.answer for i in reader.items("a; b", rule, _AUTO)] == ["a", "b"]


_WORDS = """
from omnia.core.language.notes.items.splitting import ItemSplitter


class Words(ItemSplitter):
    def split(self, field: str) -> list[str]:
        return field.split()
"""


class TestInAFolder:
    def test_its_python_rules_are_the_ones_in_that_folder(self, tmp_path):
        slug = CodeStore(tmp_path / "my_feature").write(ITEMS, _WORDS)
        rule = ExtractionRule("python", code=slug)

        items = ItemReader.in_folder(tmp_path, "my_feature").items("a b", rule, _AUTO)

        assert [item.answer for item in items] == ["a", "b"]
