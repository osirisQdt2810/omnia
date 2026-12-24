"""By sounds, a candidate is weighed only when the phonemes recognised in the take are close to
its own: edit similarity and length."""

from __future__ import annotations

import math

import pytest

from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic.sound_gate import (
    SoundGate,
)


class TestFits:
    @pytest.mark.parametrize(
        ("candidate", "heard"),
        [
            (("p", "aʊ", "n", "s"), ("p", "aʊ", "n", "s")),  # pounce, written "Pounds."
            (("h", "aɪ"), ("h", "aɪ")),  # high
            (
                ("ɡ", "ɜː", "k", "ɪ", "n"),
                ("ɡ", "ɜː", "k", "ɪ", "ŋ"),
            ),  # gherkin, one slip
        ],
    )
    def test_the_answers_own_sounds_fit(self, candidate, heard):
        assert SoundGate().fits(candidate, heard)

    @pytest.mark.parametrize(
        ("candidate", "heard"),
        [
            (("d", "ɑ", "l", "f", "ɪ", "n"), ("d", "oʊ")),  # dolphin for "D'oh."
            (("s", "w", "aɪ", "p"), ("s", "oʊ", "s", "oʊ")),  # swipe for "So, so."
            ((), ("p", "aʊ", "n", "s")),  # phonemes unknown
            (("p", "aʊ", "n", "s"), ()),  # nothing heard
        ],
    )
    def test_other_sounds_do_not(self, candidate, heard):
        assert not SoundGate().fits(candidate, heard)

    @pytest.mark.parametrize(
        "heard",
        [
            ("ɪ", "n", "s", "iː"),  # a British voice
            ("eɪ", "n", "s", "uː"),  # an Australian one
            ("i", "n", "s", "i"),  # an Irish one
        ],
    )
    def test_an_accent_moves_vowels_and_the_answer_still_fits(self, heard):
        assert SoundGate().fits(("ɛ", "n", "s", "uː"), heard)

    @pytest.mark.parametrize(
        ("candidate", "heard"),
        [
            (
                ("ʃ", "iː", "p"),
                ("ʃ", "ɪ"),
            ),  # sheep: "ship" with its end lost, its /ɪ/ kept
            (("s", "ɪ", "k"), ("θ", "ɛ", "k")),  # sick: "thick"
            (("b", "æ", "n"), ("p", "ɛ", "ŋ")),  # ban: "bang"
        ],
    )
    def test_a_consonant_off_as_well_does_not(self, candidate, heard):
        assert not SoundGate().fits(candidate, heard)

    def test_a_vowel_costs_less_the_nearer_it_is(self):
        def alike(vowel: str) -> float:
            return SoundGate.similarity(("b", "ɪ", "t"), ("b", vowel, "t"))

        assert 1.0 > alike("iː") > alike("ɛ") > alike("ɑː") > 2 / 3

    @pytest.mark.parametrize(("one", "other"), [("ɾ", "t"), ("i", "iː"), ("ɚ", "ə")])
    def test_one_sound_written_two_ways_costs_nothing(self, one, other):
        assert SoundGate.similarity(("b", one), ("b", other)) == 1.0

    def test_butter_with_a_tap_is_butter(self):
        assert SoundGate().fits(("b", "ʌ", "ɾ", "ɚ"), ("b", "ʊ", "t", "ə"))

    def test_the_british_and_the_american_go_are_near(self):
        assert SoundGate.similarity(("ɡ", "oʊ"), ("ɡ", "əʊ")) > 0.75

    def test_a_consonant_costs_a_whole_edit_however_near(self):
        crab, crap = ("k", "ɹ", "æ", "b"), ("k", "ɹ", "æ", "p")

        assert SoundGate.similarity(crab, crap) == 0.75

    def test_similarity_is_one_minus_the_edit_distance_over_the_longer(self):
        assert (
            SoundGate.similarity(("s", "w", "aɪ", "p"), ("s", "oʊ", "s", "oʊ")) == 0.25
        )
        assert SoundGate.similarity(("a", "b"), ("a", "b")) == 1.0


class TestScreen:
    def test_the_transcript_stays_and_an_unfit_candidate_cannot_win(self):
        screened = SoundGate().screen(
            (-1.3, -1.25, -0.9),
            ((), ("d", "ɑ", "l", "f", "ɪ", "n"), ("d", "oʊ")),
            ("d", "oʊ"),
        )

        assert screened[0] == -1.3 and screened[2] == -0.9
        assert math.isinf(screened[1]) and screened[1] < 0
