"""Private-looking text out of a question before anything reads it."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.guard import REMOVED, QuestionRedactor


class TestRedact:
    @pytest.mark.parametrize(
        "secret",
        [
            "sk-test-SECRET1234567890abcd",
            "AIzaSyA1234567890abcdefghijklmn",
            "Bearer abcdef1234567890",
            "ghp_abcdefghijklmnopqrstuvwxyz12",
            "hf_abcdefghijklmnopqrstuvwxyz",
            "learner@example.com",
            "+84 912 345 678",
            "4111 1111 1111 1111",
        ],
    )
    def test_each_kind_is_removed_and_said_so(self, secret):
        text, changed = QuestionRedactor().redact(f"My key {secret} fails, why?")

        assert secret not in text and REMOVED in text and changed

    def test_an_ordinary_question_is_untouched(self):
        question = "Why does Auto Flip wait 3 seconds on cards from 2024?"

        assert QuestionRedactor().redact(question) == (question, False)
