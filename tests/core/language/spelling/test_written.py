"""Which ways of writing a word count as it (pure)."""

from __future__ import annotations

import pytest

from omnia.core.language.spelling import WrittenWord
from tests.core.language.spelling.cases import OTHER, SAME


class TestSame:
    @pytest.mark.parametrize(("asked", "given"), SAME)
    def test_one_word_written_two_ways(self, asked, given):
        assert WrittenWord.same(asked, given)

    @pytest.mark.parametrize(("asked", "given"), OTHER)
    def test_two_words(self, asked, given):
        assert not WrittenWord.same(asked, given)

    @pytest.mark.parametrize("mark", ["\u2014", "&", "\u266a", ""])
    def test_a_mark_has_no_form(self, mark):
        assert WrittenWord.forms(mark) == frozenset()
