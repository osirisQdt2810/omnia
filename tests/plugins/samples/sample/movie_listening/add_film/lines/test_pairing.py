from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.lines import (
    TranslationPairing,
)
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


class TestPair:
    def test_each_translation_goes_under_the_line_it_shares_most_time_with(self):
        english = [line(0, 2, "a"), line(2, 4, "b"), line(10, 12, "c")]
        vietnamese = [line(0.2, 2.1, "A"), line(2.2, 3, "B1"), line(3, 4.2, "B2")]

        paired = TranslationPairing().pair(english, vietnamese)

        assert [one.vi for one in paired] == ["A", "B1 B2", ""]

    def test_a_translation_said_where_nothing_is_written_is_left_out(self):
        paired = TranslationPairing().pair(
            [line(0, 1, "a")], [line(0.9, 5, "far"), line(7, 8, "away")]
        )

        assert paired[0].vi == ""
