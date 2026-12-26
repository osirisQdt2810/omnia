"""An answer said again: the share of its words, as the card's page counts them."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import WordsSaid


class TestTheShare:
    @pytest.mark.parametrize(
        ("said", "got", "of"),
        [
            ("Thirty-four, actually.", 3, 3),
            ("thirty four actually", 3, 3),
            ("Thirty actually", 2, 3),
            ("Thirty four and actually", 3, 4),
            ("actually thirty four", 2, 3),
            ("", 0, 3),
        ],
    )
    def test_case_and_punctuation_do_not_count_and_extra_words_do(self, said, got, of):
        words = WordsSaid.compare("Thirty-four, actually.", said)

        assert (words.got, words.of) == (got, of)

    def test_an_apostrophe_is_no_letter(self):
        assert WordsSaid.compare("It’s mine", "Its mine").share == 1.0

    def test_nothing_against_nothing_is_no_share(self):
        assert WordsSaid.compare("", "").share == 0.0
