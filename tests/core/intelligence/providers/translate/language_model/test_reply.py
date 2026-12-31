"""Tests for taking the translation out of what a model wrote around it."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.translate.language_model import ReplyCleaner


class TestWhatIsTakenOff:
    @pytest.mark.parametrize(
        "reply",
        [
            "Xin chào",
            "  Xin chào\n",
            "```\nXin chào\n```",
            "```text\nXin chào\n```",
            '"Xin chào"',
            "“Xin chào”",
            "«Xin chào»",
            "Translation: Xin chào",
            "**Translation:** Xin chào",
            "Vietnamese translation:\nXin chào",
            "Here is the translation: Xin chào",
            "Bản dịch: Xin chào",
            'Translation: "Xin chào"',
            "<think>It is a greeting.</think>\n\nXin chào",
            "It is a greeting.\n</think>\nXin chào",
            "<<<TEXT\nXin chào\nTEXT>>>",
        ],
    )
    def test_only_the_translation_is_left(self, reply):
        assert ReplyCleaner("Hello").clean(reply) == "Xin chào"

    @pytest.mark.parametrize(
        "reply", ["", "  \n", "<think>x</think>", "<think>cut", '""']
    )
    def test_a_reply_with_no_translation_is_empty(self, reply):
        assert ReplyCleaner("Hello").clean(reply) == ""


class TestWhatIsKept:
    def test_line_breaks(self):
        assert ReplyCleaner("a\n\nb").clean("một\n\nhai\n") == "một\n\nhai"

    def test_quotes_the_original_has(self):
        assert ReplyCleaner('"Hello"').clean("“Xin chào”") == "“Xin chào”"

    def test_two_quoted_words_are_not_one_quoted_reply(self):
        reply = '"Có" và "không"'

        assert ReplyCleaner("Yes and no").clean(reply) == reply

    def test_a_label_the_original_has(self):
        cleaner = ReplyCleaner("Translation: a short history")

        assert cleaner.clean("Bản dịch: lược sử") == "Bản dịch: lược sử"

    def test_a_code_block_the_original_has(self):
        code = "```\nprint(1)\n```"

        assert ReplyCleaner(code).clean(code) == code

    def test_a_think_tag_the_original_is_about(self):
        original = "The model writes <think> and </think>."
        reply = "Model viết <think> và </think>."

        assert ReplyCleaner(original).clean(reply) == reply
