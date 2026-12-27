from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.recordings import SpokenWord
from omnia.plugins.samples.sample.movie_listening.add_film.hearing import LineBuilder


def _words(text, start=0.0, each=0.3, sure=None):
    return [
        SpokenWord(word, start + n * each, start + (n + 1) * each, sure)
        for n, word in enumerate(text.split())
    ]


class TestLines:
    def test_a_sentence_ends_a_line(self):
        lines = LineBuilder().lines(_words("Are you ready? Of course you are."))

        assert [one.text for one in lines] == ["Are you ready?", "Of course you are."]
        assert lines[0].timed and lines[0].starts[1] == pytest.approx(0.3)

    def test_a_title_does_not(self):
        assert len(LineBuilder().lines(_words("Mr. Smith is here."))) == 1

    def test_a_pause_does(self):
        words = _words("wait here") + _words("come on", start=5)

        assert [one.text for one in LineBuilder().lines(words)] == [
            "wait here",
            "come on",
        ]

    def test_a_long_sentence_is_cut_after_its_comma_and_leaves_no_word_alone(self):
        text = (
            "You have your robotics and your very old hand, and I just want to be "
            "awesome in space."
        )

        lines = LineBuilder().lines(_words(text))

        assert " ".join(one.text for one in lines) == text
        assert lines[0].text.endswith("hand,")
        assert all(len(one.words) > 2 for one in lines)

    def test_a_word_stretched_over_the_quiet_before_it_is_trimmed(self):
        (only,) = LineBuilder().lines([SpokenWord("Now.", 2.0, 9.0)])

        assert only.start == pytest.approx(8.4)

    def test_no_line_runs_into_the_next(self):
        words = [SpokenWord("One.", 0, 1.1), SpokenWord("Two.", 1.0, 1.6)]

        lines = LineBuilder().lines(words)

        assert lines[0].end <= lines[1].start

    def test_how_sure_the_model_was_is_kept_only_when_it_says(self):
        assert LineBuilder().lines(_words("Go on.", sure=0.5))[0].sure == 0.5
        assert LineBuilder().lines(_words("Go on."))[0].sure is None
