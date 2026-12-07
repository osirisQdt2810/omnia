"""Text as search terms: the same for a guide and a question, in English and Vietnamese."""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer, fold


class TestWords:
    def test_a_question_keeps_the_accents_it_was_typed_with(self):
        tokenizer = Tokenizer()

        assert tokenizer.words("Đồng Bộ") == ["đồng", "bộ"]
        assert tokenizer.words("dong bo") == ["dong", "bo"]
        assert tokenizer.folded_words("Đồng Bộ") == ["dong", "bo"]

    def test_english_function_words_go(self):
        assert Tokenizer().words("What happens if I use the timer?") == ["timer"]

    def test_vietnamese_function_words_go_with_or_without_accents(self):
        tokenizer = Tokenizer()

        assert tokenizer.words("làm sao để bật đồng bộ") == ["bật", "đồng", "bộ"]
        assert tokenizer.words("lam sao de bat dong bo") == ["bat", "dong", "bo"]

    def test_a_vietnamese_card_is_not_the_english_stopword(self):
        assert Tokenizer().words("thẻ") == ["thẻ"]

    def test_unaccented_vietnamese_keeps_its_subject(self):
        tokenizer = Tokenizer()

        assert "the" in tokenizer.words("Bo the cua toi bi loi")
        assert "the" in tokenizer.words("The moi moi ngay la gi?")
        assert "the" not in tokenizer.words("What is the capital of France?")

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


class TestIndexTerms:
    def test_a_guide_word_is_indexed_folded_and_as_written(self):
        terms = Tokenizer().index_terms("bộ thẻ")

        assert {"bo", "the", "bo+the", "bộ", "thẻ", "bộ+thẻ"} <= set(terms)

    def test_an_accented_question_meets_only_the_word_it_typed(self):
        tokenizer = Tokenizer()
        guide = set(tokenizer.index_terms("căn chỉnh"))

        assert "cân" not in guide and tokenizer.words("cân") == ["cân"]
        assert "can" in guide  # typed without accents, it still meets the folded form

    def test_english_is_indexed_once(self):
        assert Tokenizer().index_terms("Auto Flip") == ["auto", "flip", "auto+flip"]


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
