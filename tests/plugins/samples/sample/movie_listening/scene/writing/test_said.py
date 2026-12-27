"""How a line is said: the little words, contractions, numbers, names (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.scene.fields import FilmLine
from omnia.plugins.samples.sample.movie_listening.scene.writing import SpokenIpa


@pytest.fixture(scope="module")
def said() -> SpokenIpa:
    return SpokenIpa()


class TestWords:
    def test_one_item_for_each_written_word(self, said):
        line = "Theo, the boat takes two bags, and you've already filled three."

        assert said.words(line) == tuple(
            [
                "ˈθioʊ",
                "ðə",
                "boʊt",
                "teɪks",
                "tu",
                "bæɡz",
                "ənd",
                "juv",
                "ɔlˈrɛdi",
                "fɪld",
                "θri",
            ]
        )

    @pytest.mark.parametrize(
        ("text", "ipa"),
        [
            ("Look at me", "lʊk ət mi"),
            ("What are you looking at?", "wʌt ɑr ju ˈlʊkɪŋ æt"),
            ("The only one", "ði ˈoʊnli wʌn"),
            ("the lamp", "ðə læmp"),
            ("Come with us", "kʌm wɪð ʌs"),
        ],
    )
    def test_a_little_word_is_weak_before_another_and_full_at_the_end(
        self, said, text, ipa
    ):
        assert " ".join(said.words(text)) == ipa

    @pytest.mark.parametrize(
        ("word", "ipa"),
        [
            ("couldn’t", "ˈkʊdənt"),
            ("It's", "ɪts"),
            ("he’s", "hiz"),
            ("father's", "ˈfɑðɚz"),
            ("thirty", "ˈθɝti"),
            ("21", "ˈtwɛntiwʌn"),
            ("“Fine.”", "faɪn"),
        ],
    )
    def test_contractions_possessives_numbers_and_marks(self, said, word, ipa):
        assert said.words(word) == (ipa,)

    @pytest.mark.parametrize("word", ["Zorblax", "1984", "—", "Zorblax-like"])
    def test_what_the_dictionary_does_not_know_is_left_empty(self, said, word):
        assert said.words(word) == ("",)


class TestTheField:
    def test_the_lines_of_a_clip(self, said):
        lines = [FilmLine(1, 2, "Go home."), FilmLine(3, 4, "Zorblax!")]

        assert said.field(lines) == "0:01.0 = ɡoʊ hoʊm"
