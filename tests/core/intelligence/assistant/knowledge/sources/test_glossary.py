"""The code's words for the learner's, added to a code search."""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from omnia.core.intelligence.assistant.knowledge.sources import CodeGlossary


class TestExpand:
    def test_order_and_grade_find_the_ease_pipeline_s_words(self):
        expanded = CodeGlossary(Tokenizer()).expand("In what order are grades applied?")

        assert "priority" in expanded and "ease" in expanded

    def test_a_vietnamese_question_keeps_its_english_names_only(self):
        expanded = CodeGlossary(Tokenizer()).expand(
            "Typing Accuracy và Overdue Guard áp dụng theo thứ tự nào?"
        )

        first, added = expanded.split("\n")
        assert first.startswith("Typing Accuracy Overdue Guard")
        assert "dụng" not in first and "thứ" not in first
        assert "priority" in added

    def test_a_question_with_no_glossary_word_is_left_as_it_is(self):
        assert CodeGlossary(Tokenizer()).expand("Sync my decks") == "Sync my decks"
