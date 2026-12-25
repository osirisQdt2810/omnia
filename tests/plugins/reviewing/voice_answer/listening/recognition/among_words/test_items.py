"""Word list on the back: the items' own list is the prompt, and silence says no item."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.infer.hearing import ScoreSheet
from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    AnswerHint,
    HintAids,
    HintCard,
    ItemsHint,
    WordListHint,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import PromptedStt

_BACK = HintCard(expected="done\nbrave\ncourageous", language="en")


def _hear(told, untold, heard):
    def sheet(audio, candidates, language):
        phonemes = tuple(("b", "ɹ", "eɪ", "v") for _ in candidates)
        return ScoreSheet((-1.0,) * len(candidates), phonemes, heard, "espeak-ipa")

    front = WordListHint(HintCard("bold", by_sounds=True), HintAids(sheet=sheet))
    stt = PromptedStt(Transcript(untold, 0.5), Transcript(told, 0.9))
    hint = front.for_items(_BACK)
    return hint.transcribe(stt, b"wav", language="en"), stt


def test_the_list_is_sent_as_every_prompted_level_sends_it():
    hint = WordListHint(HintCard("bold")).for_items(_BACK)

    assert isinstance(hint, ItemsHint) and hint.strength == "word_list"
    assert hint.prompt() == AnswerHint(_BACK).prompt()


def test_an_item_said_is_kept_and_not_heard_again():
    hearing, stt = _hear("Brave.", "Thank you.", ("b", "ɹ", "eɪ", "v"))

    assert hearing.transcript.text == "Brave." and len(stt.heard) == 1


@pytest.mark.parametrize("told", ["Brave.", "Done.", "Done, brave, courageous."])
def test_silence_says_no_item_and_not_the_word(told):
    assert _hear(told, "", ())[0].transcript.text == ""
    assert _hear(told, "Thank you.", tuple("abcdefgh"))[0].transcript.text == ""


def test_another_word_is_left_to_the_items_own_check():
    hearing, stt = _hear("Brain.", "Brain.", ("b", "ɹ", "eɪ", "n"))

    assert hearing.transcript.text == "Brain." and len(stt.heard) == 1
