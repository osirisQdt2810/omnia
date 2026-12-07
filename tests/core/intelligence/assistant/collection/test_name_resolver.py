"""Which deck and note type names a question uses, however it is typed (EN/VI, typos)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.collection import NameResolver
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer

_NAMES = [
    "Default",
    "Longman Picture",
    "Longman Picture::Unit 1",
    "Spanish",
    "Từ vựng IELTS",
    "Basic (type in the answer)",
]


@pytest.fixture
def resolver():
    return NameResolver(Tokenizer())


class TestFind:
    @pytest.mark.parametrize(
        "question",
        [
            "When I study my Longman Picture deck, what happens?",
            "why is longman pictures so slow",
            "My longmann picture deck shows no new cards",
        ],
    )
    def test_a_name_is_found_however_typed(self, resolver, question):
        assert resolver.find(question, _NAMES)[0] == "Longman Picture"

    def test_vietnamese_with_or_without_accents(self, resolver):
        with_accents = resolver.find("Bộ thẻ Từ vựng IELTS của tôi", _NAMES)
        without = resolver.find("bo the tu vung ielts cua toi bi loi", _NAMES)

        assert with_accents == without == ["Từ vựng IELTS"]

    def test_a_subdeck_by_its_path_or_its_last_part(self, resolver):
        assert resolver.find("Longman Picture Unit 1 deck", _NAMES)[0] == (
            "Longman Picture::Unit 1"
        )
        assert resolver.find("How many cards are due in unit 1?", _NAMES) == [
            "Longman Picture::Unit 1"
        ]

    def test_a_one_word_name_needs_the_question_to_be_about_anki(self, resolver):
        assert resolver.find("How do I say hello in Spanish?", _NAMES) == []
        assert resolver.find("How many cards are due in Spanish?", _NAMES) == [
            "Spanish"
        ]
        assert resolver.find("What is the default learning step?", _NAMES) == []

    def test_unrelated_words_find_nothing(self, resolver):
        assert resolver.find("How does FSRS pick an interval?", _NAMES) == []

    def test_the_limit_and_most_specific_first(self, resolver):
        found = resolver.find(
            "Compare my Longman Picture and Spanish decks", _NAMES, limit=1
        )

        assert found == ["Longman Picture"]


class TestMentions:
    def test_it_counts_each_name_used(self, resolver):
        assert resolver.mentions("Longman Picture vs Spanish deck", _NAMES) == 2
        assert resolver.mentions("How do I cook pasta?", _NAMES) == 0
