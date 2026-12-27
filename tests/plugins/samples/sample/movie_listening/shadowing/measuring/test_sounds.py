"""The sounds of the words that were said."""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.phonemes import (
    SoundCheck,
    SoundDiff,
    WordSounds,
)
from omnia.core.intelligence.speech.pronunciation.phonemes.aligner import (
    PhonemeAlignment,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring import (
    Slip,
    TakeResult,
)
from tests.plugins.samples.sample.movie_listening.shadowing.takes import LINE, said


def check(**wrong: tuple[str, str, str]) -> SoundCheck:
    """The line's words, two sounds each; ``wrong``: a word's one difference."""
    rows = [
        WordSounds(
            word,
            ("a", "b"),
            ("a", "b"),
            (
                tuple(
                    SoundDiff(op, expected, heard, word)
                    for op, expected, heard in [wrong[word]]
                )
                if word in wrong
                else ()
            ),
        )
        for word in ("Theo", "the", "boat", "takes", "two", "bags")
    ]
    return SoundCheck(tuple(rows), (), PhonemeAlignment(()))


def _sounds(found: SoundCheck, text: str = "Theo the boat takes two bags"):
    return TakeResult(LINE, said(text), found).sounds


class TestSounds:
    def test_a_sound_heard_as_another_or_not_at_all_counts(self):
        sounds = _sounds(check(Theo=("sub", "θ", "t"), boat=("miss", "t", "")))

        assert (sounds.got, sounds.of) == (10, 12)
        assert sounds.slips == (Slip(0, "θ", "t"), Slip(2, "t", ""))

    def test_a_word_not_heard_is_not_counted_twice(self):
        sounds = _sounds(check(boat=("miss", "b", "")), "Theo the takes two bags")

        assert (sounds.got, sounds.of) == (10, 10)

    def test_an_accent_a_weak_vowel_and_a_sound_too_many_do_not(self):
        found = check(
            two=("sub", "t", "d"), the=("sub", "ə", "iː"), bags=("extra", "", "s")
        )

        assert _sounds(found).slips == ()

    def test_without_a_sounds_model_there_is_no_number(self):
        assert TakeResult(LINE, said("Theo the boat")).sounds is None
        nothing = SoundCheck((WordSounds("Theo"),), (), PhonemeAlignment(()))
        assert _sounds(nothing) is None
