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
