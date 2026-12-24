"""What a card asks to hear: its text, and the language given or guessed."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_sound.saying import SayRequest


class TestSayRequest:
    @pytest.mark.parametrize(
        ("data", "language"),
        [
            ({"text": "medley", "lang": "fr"}, "fr"),
            ({"text": "medley"}, "en"),
            ({"text": "dũng cảm"}, "vi"),
            ({"text": "medley", "lang": ""}, "en"),
            ({"text": "medley", "lang": 5}, "en"),
            ({"text": "123"}, "en"),
        ],
    )
    def test_the_language_given_else_guessed_else_english(self, data, language):
        assert SayRequest.read(data).language == language

    def test_two_hundred_characters_without_the_spaces_around_them(self):
        request = SayRequest.read({"text": f"  {'a' * 200} "})

        assert request.text == "a" * 200 and request.raw == f"  {'a' * 200} "
