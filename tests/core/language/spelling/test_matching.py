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
