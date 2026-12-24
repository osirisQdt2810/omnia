"""A deck's name spelling a topic tag: whole words, word starts, initials of words in a row."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.study_path.decks.likeness import (
    NameLikeness,
)

LIKENESS = NameLikeness()


class TestWords:
    def test_the_number_case_and_small_words_go(self):
        assert LIKENESS.words("01 Networking and APIs") == ["networking", "apis"]
        assert LIKENESS.words("Real-world solutions") == ["real", "world", "solutions"]


class TestSpelled:
    @pytest.mark.parametrize(
        ("topic", "deck"),
        [
            ("networking-apis", "02 Networking and APIs"),
            ("observability-ops", "08 Observability and operations"),
            ("project-mgmt", "Project Management"),
            ("classic-ds", "01 Data Structures (Classic)"),
            ("datastructs", "01 Data Structures"),
            ("api", "APIs"),
            ("rag", "02 RAG"),
        ],
    )
    def test_a_fully_spelled_tag_scores_above_a_half(self, topic, deck):
        assert LIKENESS.score(topic, deck) > 0.5

    def test_the_same_name_scores_one(self):
        assert LIKENESS.score("http-apis", "02 HTTP and APIs") == 1.0

    def test_the_more_of_the_name_it_uses_the_better(self):
        plain = LIKENESS.score("ds", "Data Structures")
        wider = LIKENESS.score("ds", "Data Structures (Classic)")

        assert plain == 1.0 and 0.5 < wider < plain


class TestNotSpelled:
    @pytest.mark.parametrize(
        ("topic", "deck"),
        [
            ("classic-ds", "Advanced Data Structures"),  # "classic" is missing
            ("ml", "Machine"),  # initials need two words
            ("op", "Operations"),  # a start needs three letters
            ("pos", "Operations"),  # a short form starts with the word's first letter
            ("caching", "Networking"),
            ("", "Networking"),
            ("networking", "01"),
        ],
    )
    def test_a_word_the_name_misses_scores_zero(self, topic, deck):
        assert LIKENESS.score(topic, deck) == 0.0

    def test_one_deck_word_spells_one_tag_word(self):
        assert LIKENESS.score("api-api", "APIs") == 0.0
