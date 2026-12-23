"""The judge's shortcut: what was heard is the answer word for word (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.judging import ExactWords


class TestTheShortcut:
    def test_case_punctuation_and_fillers_aside(self):
        assert ExactWords("en").said("Um, Pounce.", "pounce")
        assert ExactWords("en").said("in the long run", "In the long run!")

    def test_with_stem_on_another_form_is_the_answer(self):
        assert ExactWords("en", stem=True).said("invested", "invest")
        assert ExactWords("en", stem=True).said("bounced back", "bounce back")

    def test_with_stem_off_only_the_word_itself(self):
        assert not ExactWords("en", stem=False).said("invested", "invest")
        assert ExactWords("en", stem=False).said("invest", "invest")

    def test_a_compound_joined_or_split_is_the_same_answer(self):
        assert ExactWords("en").said("nail brush", "nailbrush")
        assert ExactWords("en").said("icecream", "ice-cream")
        assert not ExactWords("en").said("then ail", "the nail")

    def test_one_line_of_several(self):
        assert ExactWords("en").said("spring", "pounce\nspring")

    def test_another_word_or_more_words_is_not(self):
        assert not ExactWords("en").said("pounds", "pounce")
        assert not ExactWords("en").said("pounce and leap", "pounce")
        assert not ExactWords("en").said("", "pounce")


class TestTheFind:
    def test_the_words_found_are_the_answer_not_another_form(self):
        assert ExactWords("en").found("Pounce", "pounce")
        assert not ExactWords("en").found("pounced", "pounce")
