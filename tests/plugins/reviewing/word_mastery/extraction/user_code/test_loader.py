"""A custom rule compiled into its one class, by Omnia's user-code machinery."""

from __future__ import annotations

import pytest

from omnia.core.system.user_code import UserCodeError
from omnia.plugins.reviewing.word_mastery.extraction.items import ItemSplitter
from omnia.plugins.reviewing.word_mastery.extraction.user_code import (
    ITEMS,
    CodeLoader,
    CodeStore,
)

_GOOD = """
from omnia.plugins.reviewing.word_mastery.extraction.items.splitter import ItemSplitter


class Words(ItemSplitter):
    def split(self, field: str) -> list[str]:
        return field.split()
"""


class TestCompiling:
    def test_the_one_subclass(self):
        cls = CodeLoader().compile(_GOOD, ItemSplitter)
        assert cls().split("a b") == ["a", "b"]

    def test_none_or_two_is_refused(self):
        with pytest.raises(UserCodeError, match="exactly one subclass"):
            CodeLoader().compile("x = 1\n", ItemSplitter)
        twice = _GOOD + "\n\nclass More(Words):\n    pass\n"
        with pytest.raises(UserCodeError, match="exactly one subclass"):
            CodeLoader().compile(twice, ItemSplitter)

    def test_the_guard_refuses_what_a_rule_may_not_reach(self):
        with pytest.raises(UserCodeError, match="may not import 'os'"):
            CodeLoader().compile("import os\n" + _GOOD, ItemSplitter)
        with pytest.raises(UserCodeError, match="syntax error on line 2"):
            CodeLoader().compile("x = 1\ndef (:\n", ItemSplitter)

    def test_a_rule_that_raises_while_loading(self):
        with pytest.raises(UserCodeError, match="ZeroDivisionError"):
            CodeLoader().compile("1 / 0\n", ItemSplitter)


class TestFromTheStore:
    def test_loaded_once_by_its_name(self, tmp_path):
        store = CodeStore(tmp_path)
        slug = store.write(ITEMS, _GOOD)
        loader = CodeLoader(store)
        assert loader.load(slug, ItemSplitter) is loader.load(slug, ItemSplitter)

    def test_a_file_not_on_this_computer(self, tmp_path):
        with pytest.raises(UserCodeError, match="not on this computer"):
            CodeLoader(CodeStore(tmp_path)).load("items-0000000000000000", ItemSplitter)
