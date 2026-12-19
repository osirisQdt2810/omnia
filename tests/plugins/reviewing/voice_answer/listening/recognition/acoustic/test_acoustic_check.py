"""Acoustic check: heard untold, then scored; the answer accepted when the audio fits it."""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    AcousticCheck,
    HintAids,
    HintCard,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import PromptedStt

#: whisper-base on a TTS "pounce": what it heard, and the two candidates' scores.
SCORES = {"Pounds.": -0.9004, "Pounce.": -1.3648}


def _check(scorer=None, ratio=0.5, expected="pounce"):
    calls = []

    def score(audio, candidates, language):
        calls.append((audio, list(candidates), language))
        return [SCORES.get(c, -9.0) for c in candidates]

    hint = AcousticCheck(
        HintCard(expected=expected, language="en", accept_ratio=ratio),
        HintAids(scorer=scorer or score),
    )
    return hint, calls


def test_no_prompt_is_ever_sent():
    stt = PromptedStt(Transcript("Pounds.", 0.38), Transcript("never", 1.0))
    _check()[0].transcribe(stt, b"wav")
    assert stt.heard == [""]


def test_the_answer_is_accepted_and_marked_when_the_audio_fits_it():
    hint, calls = _check()
    stt = PromptedStt(Transcript("Pounds.", 0.38, "en"), Transcript("never", 1.0))

    hearing = hint.transcribe(stt, b"wav", language="en")

    assert hearing.transcript == Transcript("Pounce.", 0.38, "en")
    assert hearing.prompt == "" and calls == [(b"wav", ["Pounds.", "Pounce."], "en")]
    assert hearing.acceptance is not None and hearing.acceptance.heard == "Pounds."
    assert round(hearing.acceptance.ratio, 2) == 0.63
    assert "accepted by acoustic check" in hearing.note.lower()
    assert "63%" in hearing.note


def test_below_the_ratio_what_was_heard_is_kept():
    hearing = _check(ratio=0.8)[0].transcribe(
        PromptedStt(Transcript("Pounds.", 0.38), Transcript("", 0)), b"wav"
    )
    assert hearing.transcript.text == "Pounds." and hearing.acceptance is None


def test_a_transcript_that_says_the_answer_is_not_scored():
    hint, calls = _check()
    hearing = hint.transcribe(
        PromptedStt(Transcript("Pounce.", 0.9), Transcript("", 0)), b"wav"
    )
    assert hearing.transcript.text == "Pounce." and calls == [] and hearing.note is None


def test_no_scoring_model_or_a_failing_one_keeps_what_was_heard_and_says_why():
    stt = PromptedStt(Transcript("Pounds.", 0.38), Transcript("", 0))
    unscored = AcousticCheck(HintCard(expected="pounce")).transcribe(stt, b"wav")
    assert unscored.transcript.text == "Pounds." and "no Scoring model" in unscored.note

    def refuse(audio, candidates, language):
        raise ProviderError("This omnia-infer cannot score transcripts.")

    failed = _check(scorer=refuse)[0].transcribe(stt, b"wav")
    assert failed.transcript.text == "Pounds." and "cannot score" in failed.note


def test_without_a_scoring_model_it_lacks_one():
    card = HintCard(expected="pounce", language="en")
    assert (
        AcousticCheck(card)
        .missing("whisper-base")
        .startswith("Missing: a Scoring model.")
    )
    scored = AcousticCheck(card, HintAids(scorer=lambda a, c, lang: [0.0]))
    assert scored.missing("whisper-base") is None
