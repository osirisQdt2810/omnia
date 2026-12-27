"""Which words of a line were given, in order (pure)."""

from __future__ import annotations

import pytest

from omnia.core.language.spelling import WordMatch
from tests.core.language.spelling.cases import LINES


class TestCompare:
    @pytest.mark.parametrize(("line", "given", "ok", "extra"), LINES)
    def test_the_most_words_that_stand_in_their_order(self, line, given, ok, extra):
        found = WordMatch.compare(line.split(), given)

        assert (list(found.ok), found.extra) == (ok, extra)

    def test_how_many_of_how_many(self):
        found = WordMatch.compare(["Fine", "—", "go", "home"], "fine home")

        assert (found.got, found.of) == (2, 3)

    def test_which_given_words_stand_for_which(self):
        found = WordMatch.compare(
            ["He's", "—", "at", "the", "lamppost"],
            ["so", "he", "is", "the", "lamp", "post"],
        )

        assert found.given == ((1, 2), None, None, (3, 3), (4, 5))

    def test_two_words_given_as_one_have_it_at_the_first(self):
        assert WordMatch.compare(["he", "is"], "he's").given == ((0, 0), None)
