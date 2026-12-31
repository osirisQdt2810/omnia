"""Tests for what makes two selections one question."""

from __future__ import annotations

from dataclasses import replace

import pytest

from omnia.plugins.intelligence.translate.translating import TranslationQuestion

_ASKED = TranslationQuestion("Let's go.", "Vietnamese", "openai/gpt", "be brief")


class TestTheKey:
    @pytest.mark.parametrize(
        "change",
        [
            {"text": "Let's go?"},
            {"text": "Let's\ngo."},
            {"target": "French"},
            {"model": "gemini/gpt"},
            {"instructions": ""},
        ],
    )
    def test_each_part_makes_another_question(self, change):
        assert replace(_ASKED, **change).digest() != _ASKED.digest()

    def test_the_same_parts_are_the_same_question(self):
        assert replace(_ASKED).digest() == _ASKED.digest()
        assert len(_ASKED.digest()) == 32

    def test_a_word_moved_between_two_parts_is_not_the_same_question(self):
        one = TranslationQuestion("a", "b c")
        other = TranslationQuestion("a b", "c")

        assert one.digest() != other.digest()
