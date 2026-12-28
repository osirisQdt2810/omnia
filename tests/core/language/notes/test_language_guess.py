"""English or Vietnamese, from a short text (``core/language/notes/language_guess.py``, ADR-070)."""

from __future__ import annotations

import pytest

from omnia.core.language.notes import LanguageGuess


class TestLanguageGuess:
    @pytest.mark.parametrize(
        "text",
        [
            "Memory Stages là gì, cho ví dụ",
            "cảm ơn",
            "Thẻ mean2word khi bật Answer Grading thì sao?",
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

    @pytest.mark.parametrize(
        "text",
        [
            "How is my word *café* doing?",
            "What does résumé mean?",
            "How is my word piñata doing?",
            "Is my Español deck overdue?",
            "What does Dvořák mean?",
        ],
    )
    def test_one_accented_loan_word_does_not_flip_an_english_question(self, text):
        # A single Vietnamese-looking tone mark used to decide the whole text (BLOCKING, PR
        # #269 re-review): a vocabulary add-on is exactly where accented head-words live.
        assert LanguageGuess.of(text) == "en"

    @pytest.mark.parametrize("text", ["à la carte", "São Paulo", "voilà, merci"])
    def test_an_accent_other_languages_write_too_does_not_decide_alone(self, text):
        assert LanguageGuess.of(text) == "en"

    @pytest.mark.parametrize(
        "text", ["bà", "mì quảng", "cà phê", "là gì", "Auto Flip với cards thì sao?"]
    )
    def test_that_accent_counts_where_the_text_could_be_vietnamese(self, text):
        assert LanguageGuess.of(text) == "vi"

    @pytest.mark.parametrize("text", ["café", "résumé", "piñata", "naïve café"])
    def test_a_lone_loan_word_is_english(self, text):
        # A note's item is often one word: its accents alone do not make it Vietnamese.
        assert LanguageGuess.of(text) == "en"

    @pytest.mark.parametrize("text", ["cá", "người", "nghiêng", "khuyến", "đi"])
    def test_a_lone_vietnamese_word_is_vietnamese(self, text):
        assert LanguageGuess.of(text) == "vi"

    @pytest.mark.parametrize(
        "text",
        [
            "viable là gì",
            "get along with là gì?",
            "viable khác feasible thế nào",
            "present perfect continuous nghĩa là sao",
        ],
    )
    def test_a_foreign_word_asked_about_in_vietnamese_is_vietnamese(self, text):
        assert LanguageGuess.of(text) == "vi"

    def test_a_text_with_no_letters_keeps_the_fallback(self):
        assert LanguageGuess.of("603?", fallback="vi") == "vi"
