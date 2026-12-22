"""A custom rule compiled into its one class, by Omnia's user-code machinery."""

from __future__ import annotations

import pytest

from omnia.core.language.notes.items.custom_rules import (
    ITEMS,
    CodeLoader,
    CodeStore,
)
from omnia.core.language.notes.items.splitting import ItemSplitter
from omnia.core.system.user_code import UserCodeError

_GOOD = """
from omnia.core.language.notes.items.splitting.splitter import ItemSplitter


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


class TestMovedImports:
    @pytest.mark.parametrize(
        ("old", "new"),
        [
            (
                "omnia.plugins.reviewing.word_mastery.extraction.items.splitter",
                "omnia.core.language.notes.items.splitting",
            ),
            (
                "omnia.plugins.reviewing.word_mastery.extraction.answer_part",
                "omnia.core.language.notes.items.answer_part",
            ),
            (
                "omnia.plugins.reviewing.word_mastery.extraction",
                "omnia.core.language.notes.items.splitting or"
                " omnia.core.language.notes.items.answer_part",
            ),
        ],
    )
    def test_the_old_path_is_refused_with_the_new_one_named(self, old, new):
        code = _GOOD.replace("omnia.core.language.notes.items.splitting.splitter", old)

        with pytest.raises(UserCodeError) as raised:
            CodeLoader().compile(code, ItemSplitter)

        assert f"imports a module that moved: use {new} instead of {old}" in str(
            raised.value
        )

    def test_every_module_it_names_instead_may_be_imported(self):
        from omnia.core.language.notes.items.custom_rules.loader import (
            _MOVED,
            RuleGuard,
        )

        named = {name for _old, new in _MOVED for name in new.split(" or ")}
        assert named <= RuleGuard.allowed

    def test_only_what_a_rule_needs_of_core_may_be_imported(self):
        allowed = "from omnia.core.language.notes.text import strip_markup\n"
        CodeLoader().compile(allowed + _GOOD, ItemSplitter)
        with pytest.raises(UserCodeError, match="may not import"):
            CodeLoader().compile(
                "from omnia.core.language.notes.items import ItemReader\n" + _GOOD,
                ItemSplitter,
            )
