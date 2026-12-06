"""English or Vietnamese, from a short text (``core/lang/language_guess.py``, ADR-070)."""

from __future__ import annotations

import pytest

from omnia.core.lang import LanguageGuess


class TestLanguageGuess:
    @pytest.mark.parametrize(
        "text",
        [
            "Memory Stages là gì, cho ví dụ",
            "cảm ơn",
            "Thẻ mean2word khi bật Typing Accuracy thì sao?",
            "lam sao de bat auto flip",
            "cam on ban",
        ],
    )
    def test_vietnamese_with_or_without_its_accents(self, text):
        assert LanguageGuess.of(text) == "vi"

    @pytest.mark.parametrize(
        "text",
        [
            "What does Memory Stages do?",
            "How is my word resilient doing?",
            "the card is on the deck",
            "hi",
        ],
    )
    def test_english(self, text):
        assert LanguageGuess.of(text, fallback="vi") == "en"

    def test_a_text_with_no_letters_keeps_the_fallback(self):
        assert LanguageGuess.of("603?", fallback="vi") == "vi"
