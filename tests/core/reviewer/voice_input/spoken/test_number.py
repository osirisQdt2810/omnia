"""A number said aloud, in English and Vietnamese, read back as a number."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.voice_input.spoken.number import SpokenNumber


class TestDigits:
    @pytest.mark.parametrize(
        ("said", "value"),
        [
            ("0.25", 0.25),
            ("1/4", 0.25),
            ("1 / 4", 0.25),
            ("-3", -3.0),
            ("- 3", -3.0),
            ("1,000", 1000.0),
            ("10 000", 10000.0),
            ("1,000.5", 1000.5),
            ("Five.", 5.0),
        ],
    )
    def test_written_numbers(self, said, value):
        assert SpokenNumber("en").parse(said) == value

    def test_a_comma_is_the_decimal_mark_in_vietnamese(self):
        assert SpokenNumber("vi").parse("0,25") == 0.25
        assert SpokenNumber("vi").parse("1.000") == 1000.0

    def test_the_other_mark_is_read_as_decimal_when_it_cannot_group_thousands(self):
        # Recognisers write either mark whatever the language.
        assert SpokenNumber("vi").parse("0.25") == 0.25
        assert SpokenNumber("en").parse("1,5") == 1.5

    @pytest.mark.parametrize("said", ["3 1 2", "12.5.3", "1/0", "", "  "])
    def test_what_is_not_one_number(self, said):
        assert SpokenNumber("en").parse(said) is None


class TestEnglishWords:
    @pytest.mark.parametrize(
        ("said", "value"),
        [
            ("zero point two five", 0.25),
            ("point five", 0.5),
            ("one quarter", 0.25),
            ("a quarter", 0.25),
            ("three quarters", 0.75),
            ("a half", 0.5),
            ("two and a half", 2.5),
            ("two thirds", 2 / 3),
            ("two over five", 0.4),
            ("twenty five", 25.0),
            ("one hundred and five", 105.0),
            ("one thousand two hundred", 1200.0),
            ("minus three", -3.0),
            ("negative point five", -0.5),
        ],
    )
    def test_words(self, said, value):
        assert SpokenNumber("en").parse(said) == pytest.approx(value)

    @pytest.mark.parametrize("said", ["about five", "two three", "true", "five apples"])
    def test_anything_else_in_it_makes_it_not_a_number(self, said):
        assert SpokenNumber("en").parse(said) is None


class TestVietnameseWords:
    @pytest.mark.parametrize(
        ("said", "value"),
        [
            ("không phẩy hai lăm", 0.25),
            ("không phẩy hai mươi lăm", 0.25),
            ("không chấm năm", 0.5),
            ("một phần tư", 0.25),
            ("ba phần tư", 0.75),
            ("một nửa", 0.5),
            ("nửa", 0.5),
            ("một rưỡi", 1.5),
            ("hai rưỡi", 2.5),
            ("mười lăm", 15.0),
            ("hai mươi mốt", 21.0),
            ("hai mươi tư", 24.0),
            ("một trăm lẻ năm", 105.0),
            ("hai nghìn", 2000.0),
            ("âm ba", -3.0),
            ("hai muoi lam", 25.0),
        ],
    )
    def test_words(self, said, value):
        assert SpokenNumber("vi").parse(said) == pytest.approx(value)

    def test_vietnamese_words_are_read_whatever_the_language(self):
        assert SpokenNumber("en").parse("hai mươi") == 20.0
