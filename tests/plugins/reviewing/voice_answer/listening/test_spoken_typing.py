"""A spoken answer typed into a ``{{type:}}`` box the way the card writes it."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.listening.spoken_typing import SpokenTyping


class TestANumberCard:
    @pytest.mark.parametrize(
        ("said", "expected", "typed"),
        [
            ("zero point two five", "0.25", "0.25"),
            ("one quarter", "1/4", "1/4"),
            ("0.25", "1/4", "1/4"),
            ("twenty five", "25", "25"),
            ("zero point three", "0.25", "0.3"),
            ("minus two", "3", "-2"),
        ],
    )
    def test_a_spoken_number_is_written_as_the_card_writes_numbers(
        self, said, expected, typed
    ):
        assert SpokenTyping("en").text_for(said, expected) == typed

    def test_in_vietnamese_with_the_cards_decimal_comma(self):
        typing = SpokenTyping("vi")

        assert typing.text_for("không phẩy hai lăm", "0,25") == "0,25"
        assert typing.text_for("không phẩy ba", "0,25") == "0,3"

    def test_words_that_are_not_a_number_are_typed_as_said(self):
        assert (
            SpokenTyping("en").text_for("about a quarter", "0.25") == "about a quarter"
        )


class TestAWordCard:
    def test_a_word_that_is_also_a_number_stays_a_word(self):
        assert SpokenTyping("en").text_for("one", "one") == "one"
        assert SpokenTyping("en").text_for("three", "the third") == "three"

    def test_any_other_answer_is_typed_as_said(self):
        assert SpokenTyping("en").text_for("Der Hund", "der Hund") == "Der Hund"
