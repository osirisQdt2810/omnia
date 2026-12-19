"""A spoken answer reduced to answer tokens: fillers, cues and stutters out (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    CleanedTranscript,
    DisfluencyCleaner,
)


def _tokens(text: str, language: str = "", protect: tuple[str, ...] = ()) -> tuple:
    return DisfluencyCleaner(language).clean(text, protect=protect).tokens


class TestNormalising:
    def test_case_and_punctuation_go(self):
        assert _tokens("The Cat, sat!") == ("the", "cat", "sat")

    @pytest.mark.parametrize(
        ("said", "tokens"),
        [
            ("I don't know", ("i", "do", "not", "know")),
            ("It’s here", ("it", "is", "here")),
            ("we can't", ("we", "can", "not")),
            ("they're ready", ("they", "are", "ready")),
            ("John's car", ("johns", "car")),
        ],
    )
    def test_contractions_are_spelled_out(self, said, tokens):
        assert _tokens(said) == tokens

    @pytest.mark.parametrize(
        ("said", "tokens"),
        [
            ("twenty one", ("21",)),
            ("twenty-one", ("21",)),
            ("21", ("21",)),
            ("three cats", ("3", "cats")),
            ("forty", ("40",)),
        ],
    )
    def test_number_words_become_digits(self, said, tokens):
        assert _tokens(said) == tokens

    def test_other_languages_keep_their_words_and_split_at_apostrophes(self):
        assert _tokens("Tiết kiệm, l'économie", "vi") == (
            "tiết",
            "kiệm",
            "l",
            "économie",
        )


class TestDisfluencies:
    def test_fillers_are_dropped(self):
        assert _tokens("uh, um, er… erm resilient hmm") == ("resilient",)

    def test_repair_cues_are_dropped_and_counted(self):
        cleaned = DisfluencyCleaner().clean("cat, sorry, no wait, I mean dog")

        assert cleaned == CleanedTranscript(("cat", "dog"), (1, 1, 1))
        assert cleaned.repairs == 3

    def test_the_longest_cue_wins(self):
        cleaned = DisfluencyCleaner().clean("cat let me try again dog")

        assert cleaned == CleanedTranscript(("cat", "dog"), (1,))

    def test_a_bare_no_before_a_target_word_is_a_cue(self):
        cleaned = DisfluencyCleaner().clean(
            "trolley, no, shopping cart", protect=("shopping", "cart")
        )

        assert cleaned == CleanedTranscript(("trolley", "shopping", "cart"), (1,))

    def test_a_no_that_is_not_before_a_target_word_is_a_word(self):
        protect = ("shopping", "cart")
        assert DisfluencyCleaner().clean("no trolley", protect=protect).cues == ()
        assert DisfluencyCleaner().clean("trolley no", protect=protect).cues == ()
        assert DisfluencyCleaner().clean(
            "no means no", protect=("no", "means", "no")
        ).tokens == ("no", "means", "no")

    def test_a_comma_keeps_a_restart_of_a_phrase_but_not_of_a_word(self):
        assert _tokens("shopping, shopping cart", protect=("shopping", "cart")) == (
            "shopping",
            "shopping",
            "cart",
        )
        assert _tokens("Hackstar, Hackstar", protect=("hackstar",)) == ("hackstar",)

    def test_immediate_repeats_collapse(self):
        assert _tokens("the the the cat sat sat") == ("the", "cat", "sat")

    def test_a_filler_between_repeats_still_collapses_them(self):
        assert _tokens("the uh the cat") == ("the", "cat")

    def test_a_word_said_twice_as_one_is_no_stutter(self):
        # Hyphenated, the target's own repeat, or the target's word when written together.
        assert _tokens("a pom-pom") == ("a", "pom", "pom")
        assert _tokens("pom pom", protect=("pom", "pom")) == ("pom", "pom")
        assert _tokens("pom pom", protect=("pompom",)) == ("pom", "pom")
        assert _tokens("the the cat", protect=("the", "cat")) == ("the", "cat")

    def test_repeats_across_a_full_stop_are_separate_tries(self):
        # "Hackstar. Hackstar. Hackstar." (three separate attempts at a one-word target): a
        # full stop is not the same breath as "the the cat", so none collapse.
        assert _tokens("Hackstar. Hackstar. Hackstar.") == (
            "hackstar",
            "hackstar",
            "hackstar",
        )
        assert _tokens("Hackstar. Hackstar. Hacksaw.") == (
            "hackstar",
            "hackstar",
            "hacksaw",
        )

    def test_the_targets_own_words_are_never_dropped(self):
        cleaned = DisfluencyCleaner().clean("I am sorry", protect=("i", "am", "sorry"))

        assert cleaned == CleanedTranscript(("i", "am", "sorry"), ())

    def test_silence_is_no_tokens(self):
        assert DisfluencyCleaner().clean("") == CleanedTranscript()
