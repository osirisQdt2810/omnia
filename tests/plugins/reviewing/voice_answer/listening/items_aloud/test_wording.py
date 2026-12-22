"""The words asking for an item aloud: each field's name as a noun, singular, with "a" or "an",
and "or done" only while the word moves on (TODO 58)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.listening.items_aloud import ItemPrompt


class TestTheNouns:
    @pytest.mark.parametrize(
        ("field", "noun"),
        [
            ("Synonyms", "synonym"),
            ("Antonyms", "antonym"),
            ("Phrases", "phrase"),
            ("Boxes", "box"),
            ("Matches", "match"),
            ("Families", "family"),
            ("Related words", "related word"),
            ("Word_family", "word family"),
            ("Meaning", "meaning"),
            ("Status", "status"),
            ("Analysis", "analysis"),
            ("Glass", "glass"),
            ("  ", ""),
        ],
    )
    def test_a_fields_name_reads_as_one_thing_it_lists(self, field, noun):
        assert ItemPrompt.noun(field) == noun


class TestTheArticle:
    @pytest.mark.parametrize(
        ("noun", "article"),
        [
            ("synonym", "a"),
            ("antonym", "an"),
            ("example", "an"),
            ("idiom", "an"),
            ("opposite", "an"),
            ("usage", "a"),
            ("unit", "a"),
            ("one-word answer", "a"),
            ("hour", "an"),
            ("collocation", "a"),
        ],
    )
    def test_it_is_chosen_by_the_first_sound(self, noun, article):
        assert ItemPrompt.article(noun) == article


class TestThePrompt:
    def test_two_fields_and_done(self):
        prompt = ItemPrompt(("Synonyms", "Antonyms"), "done")

        assert prompt.text == "Say a synonym, or an antonym, or done, to move on"

    def test_without_done_it_is_not_offered(self):
        prompt = ItemPrompt(("Synonyms", "Antonyms"))

        assert prompt.text == "Say a synonym, or an antonym, to move on"

    def test_one_field_alone_reads_without_commas(self):
        assert ItemPrompt(("Synonyms",)).text == "Say a synonym to move on"
        assert ItemPrompt(("Synonyms",), "done").text == (
            "Say a synonym, or done, to move on"
        )

    def test_next_is_said_once_the_tries_ran_out(self):
        assert ItemPrompt(("Examples",), "next").text == (
            "Say an example, or next, to move on"
        )

    def test_a_field_named_twice_is_said_once(self):
        assert ItemPrompt(("Synonyms", "synonyms", "Antonyms")).text == (
            "Say a synonym, or an antonym, to move on"
        )

    def test_no_field_says_nothing(self):
        assert ItemPrompt((), "done").text == ""
        assert ItemPrompt(("--",), "done").text == ""
