"""What a key phrase must be, and the one the rule finds."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.phrasing import (
    PhraseRule,
)


class TestFind:
    @pytest.mark.parametrize(
        "marked",
        [
            "The man is [[washing a boat]].",
            "They're [[sharing an umbrella]].",
            "Some boats have been [[tied to the pier]].",
            "There's [[a bucket beside the pier]].",
            # One word says too little: its subject comes with it.
            "A [[lantern is being lit]].",
            "The [[kettle has been filled]].",
            "Pancakes [[are being served]].",
            # A long line has a second one.
            "A [[bicycle]] has been [[left beside the door of a bakery]].",
            "Palms [[shade a playground]].",
        ],
    )
    def test_a_verb_with_what_belongs_to_it(self, marked):
        line = marked.replace("[[", "").replace("]]", "")
        assert PhraseRule.mark(line, PhraseRule.find(line)) == marked

    def test_a_long_rest_is_cut_where_a_part_begins(self):
        line = "He's putting the old boxes onto a shelf behind the counter."
        assert PhraseRule.find(line)[0] == "putting the old boxes onto a shelf"


class TestFits:
    @pytest.mark.parametrize(
        ("phrase", "fits"),
        [
            ("leaning against the wall", True),
            ("Leaning against the wall.", True),
            ("A bicycle is leaning against the wall", False),  # the whole line
            ("is", False),
            ("against the", True),
            ("lean against the wall", False),  # not the line's words
            ("eaning against", False),
            ("", False),
        ],
    )
    def test_words_of_the_line_and_worth_learning(self, phrase, fits):
        line = "A bicycle is leaning against the wall."
        assert PhraseRule.fits(line, phrase) is fits

    def test_a_small_word_alone_is_never_worth_it(self):
        assert not PhraseRule.fits("A man is on it now.", "is on")
        assert not PhraseRule.fits("A man is on it now.", "a man", second=True)

    def test_a_second_one_is_short(self):
        line = "Some passengers are waiting on a crowded platform."
        assert PhraseRule.fits(line, "passengers", second=True)
        assert not PhraseRule.fits(line, "waiting on a crowded platform", second=True)


class TestMark:
    def test_two_phrases_that_overlap_are_marked_once(self):
        line = "She's reading a map."
        assert PhraseRule.mark(line, ["reading a map", "a map"]) == (
            "She's [[reading a map]]."
        )
