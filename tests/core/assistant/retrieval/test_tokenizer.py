"""Text as search terms: the same for a guide and a question, in English and Vietnamese."""

from __future__ import annotations

from omnia.core.assistant.retrieval import Tokenizer, fold


class TestWords:
    def test_accents_are_folded_and_case_is_ignored(self):
        assert Tokenizer().words("Đồng Bộ") == ["dong", "bo"]

    def test_english_function_words_go(self):
        assert Tokenizer().words("What happens if I use the timer?") == ["timer"]

    def test_vietnamese_function_words_go_with_or_without_accents(self):
        tokenizer = Tokenizer()

        assert tokenizer.words("làm sao để bật đồng bộ") == ["bat", "dong", "bo"]
        assert tokenizer.words("lam sao de bat dong bo") == ["bat", "dong", "bo"]

    def test_a_vietnamese_card_is_not_the_english_stopword(self):
        assert Tokenizer().words("thẻ") == ["the"]

    def test_ai_and_vi_survive_when_typed_without_accents(self):
        assert Tokenizer().words("AI settings in VI") == ["ai", "setting", "vi"]

    def test_protected_terms_inside_vietnamese_still_match_english(self):
        tokenizer = Tokenizer()

        assert {"auto", "flip"} <= set(tokenizer.words("Auto Flip có tác dụng gì?"))
        assert {"auto", "flip"} <= set(tokenizer.words("What does Auto Flip do?"))

    def test_a_plural_s_is_dropped_from_a_longer_english_word(self):
        assert Tokenizer().words("cards class status") == ["card", "class", "status"]

    def test_full_width_letters_read_as_plain(self):
        assert Tokenizer().words("ＡＮＫＩ") == ["anki"]

    def test_snake_case_ids_are_their_words(self):
        assert Tokenizer().words("auto_flip") == ["auto", "flip"]

    def test_fold_drops_every_mark(self):
        assert fold("Trợ lý đây") == "Tro ly day"


class TestTerms:
    def test_adjacent_words_also_make_a_pair(self):
        assert Tokenizer().terms("Memory Stages with Auto Flip") == [
            "memory",
            "stage",
            "auto",
            "flip",
            "memory+stage",
            "stage+auto",
            "auto+flip",
        ]

    def test_empty_text_has_no_terms(self):
        assert Tokenizer().terms("") == []
