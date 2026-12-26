"""A spoken answer typed into a ``{{type:}}`` box the way the card writes it."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.listening.spoken_typing import (
    SpokenTyping,
    TranscriptCleaner,
)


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


class TestTidy:
    """With "Ignore capitalisation and end punctuation from speech" on (voice answers only)."""

    def test_a_capital_and_an_end_mark_the_card_lacks_go(self):
        tidy = SpokenTyping("en", tidy=True)

        assert (
            tidy.text_for(" Knitting needle. ", "knitting needle") == "knitting needle"
        )
        assert tidy.text_for("Knitting needle?", "knitting needle") == "knitting needle"

    def test_a_proper_noun_keeps_its_capital(self):
        assert SpokenTyping("en", tidy=True).text_for("paris", "Paris") == "Paris"

    def test_an_end_mark_the_card_has_stays(self):
        assert SpokenTyping("en", tidy=True).text_for("Stop!", "Stop!") == "Stop!"

    def test_a_wrong_answer_keeps_its_own_letters(self):
        assert (
            SpokenTyping("en", tidy=True).text_for(
                "Knitting needles", "knitting needle"
            )
            == "knitting needles"
        )
        assert SpokenTyping("en", tidy=True).text_for("Lyon", "Paris") == "Lyon"

    def test_off_it_is_typed_as_said(self):
        assert SpokenTyping("en").text_for("Paris!", "paris") == "Paris!"


class TestAModelStuckOnASound:
    """A speech model given a sound with no words repeats itself: nothing was said."""

    @pytest.mark.parametrize(
        "text",
        [
            "You can chop chop chop chop chop chop",
            "You might not perish perish perish perish perish.",
            "t Increase t Increase t Increase t Increase t Increase t",
        ],
    )
    def test_the_run_is_taken_out(self, text):
        kept = TranscriptCleaner().clean(text).split()

        assert len(kept) <= 3

    def test_a_run_alone_is_no_answer(self):
        assert TranscriptCleaner().clean("Thank you. " * 6) == ""

    def test_the_answer_before_or_after_it_stays(self):
        clean = TranscriptCleaner().clean

        assert clean("Paris. " + "Thank you. " * 5) == "Paris"
        assert clean("So so so so so, the powerhouse of the cell.") == (
            "the powerhouse of the cell"
        )

    @pytest.mark.parametrize(
        "text",
        [
            "deceased, deceased",
            "no no no no",
            "chop chop chop chop choppy",
            "1 2 3 4 5 6 7 8",
        ],
    )
    def test_an_answer_said_again_stays(self, text):
        assert TranscriptCleaner().clean(text) == text
