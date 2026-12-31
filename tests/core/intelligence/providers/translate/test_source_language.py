"""Tests for naming the language a text is in, without asking a model."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.translate import SourceLanguage


class TestWhatItNames:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("The weather is lovely today.", "English"),
            ("I met them at the café by the river.", "English"),
            ("Hôm nay trời đẹp quá.", "Vietnamese"),
            ("今日は天気がいいですね。", "Japanese"),
            ("今天天气很好。", "Chinese"),
            ("오늘 날씨가 좋네요.", "Korean"),
            ("วันนี้อากาศดี", "Thai"),
            ("Сегодня хорошая погода.", "Russian"),
        ],
    )
    def test_a_language_its_letters_or_words_tell(self, text, expected):
        assert SourceLanguage.of(text) == expected

    @pytest.mark.parametrize(
        "text",
        [
            "Il fait très beau aujourd'hui.",
            "Das Wetter ist heute sehr schön.",
            "serendipity",
            "Сьогодні гарна погода, і я щасливий.",
            "12:30",
            "",
        ],
    )
    def test_anything_else_is_not_guessed(self, text):
        assert SourceLanguage.of(text) == ""

    def test_a_word_of_another_script_does_not_name_the_sentence(self):
        assert SourceLanguage.of("The word 日本 is the name of Japan.") == "English"
