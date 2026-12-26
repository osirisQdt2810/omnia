from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.checking import ModelDoubts
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


def _doubted(*lines):
    return {finding.line for finding in ModelDoubts().check(lines)}


class TestCheck:
    def test_ordinary_talk_is_not_doubted(self):
        assert not _doubted(
            line(0, 2, "When is lunch served?", sure=0.9),
            line(3, 4, "Past the old mill.", sure=0.8),
        )

    def test_a_stock_phrase_alone_is_but_not_in_a_talk(self):
        alone = (line(0, 1, "Come in."), line(20, 21, "Thank you."))
        answered = (line(0, 1, "Here you are."), line(1.5, 2, "Thank you."))

        assert _doubted(*alone) == {1}
        assert _doubted(*answered) == set()

    def test_the_same_line_three_times_running_is(self):
        lines = [line(n, n + 0.9, "I'm not going.") for n in range(3)]

        assert _doubted(*lines) == {0, 1, 2}
        assert _doubted(*lines[:2]) == set()

    def test_more_words_than_anyone_says_in_the_time_are(self):
        assert _doubted(line(0, 0.5, "one two three four five six")) == {0}

    def test_what_the_model_was_unsure_of_is(self):
        assert _doubted(line(0, 2, "Reminder would love his.", sure=0.3)) == {0}
