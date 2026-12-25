"""Whether anybody said what a prompted take wrote: by its sounds, else heard once more untold."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.hearing import ScoreSheet
from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.spoken_proof import (
    SpokenProof,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import PromptedStt

_POUNCE = ("p", "aʊ", "n", "s")


def _sheet(heard, inventory="espeak-ipa"):
    def sheet(audio, candidates, language):
        phonemes = tuple(_POUNCE for _ in candidates)
        return ScoreSheet(
            tuple(-1.0 for _ in candidates), phonemes, tuple(heard), inventory
        )

    return sheet


def _proof(sheet, untold):
    stt = PromptedStt(Transcript(untold, 0.5), Transcript("never", 1.0))
    return SpokenProof(sheet).holds("Pounce.", stt, b"wav", "en"), stt.heard


def test_sounds_close_to_the_words_prove_them_without_hearing_again():
    assert _proof(_sheet(_POUNCE), "Thank you.") == (True, [])


def test_no_sound_at_all_is_nobody():
    assert _proof(_sheet(()), "Pounce.") == (False, [])


@pytest.mark.parametrize(
    ("untold", "spoke"),
    [("", False), ("Thank you.", False), ("Pounds.", True), ("Violin", True)],
)
def test_other_sounds_are_settled_by_the_take_heard_untold(untold, spoke):
    assert _proof(_sheet("abcdefgh"), untold) == (spoke, [""])


@pytest.mark.parametrize(
    ("untold", "spoke"), [("Okay.", False), ("pounce", True), ("", False)]
)
def test_one_or_two_other_sounds_count_only_with_the_same_words_untold(untold, spoke):
    assert _proof(_sheet(("w", "k")), untold) == (spoke, [""])


def _refuse(audio, candidates, language):
    raise ProviderError("server down")


@pytest.mark.parametrize(
    "sheet", [None, _refuse, _sheet((), inventory="")], ids=["none", "failed", "words"]
)
def test_without_sounds_the_take_heard_untold_decides(sheet):
    assert _proof(sheet, "Pounds.") == (True, [""])
    assert _proof(sheet, "Thank you.") == (False, [""])
