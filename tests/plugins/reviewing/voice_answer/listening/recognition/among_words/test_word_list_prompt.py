"""Word list: the answer among everyday words, then the Acoustic check; silence is no answer."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.infer.hearing import ScoreSheet
from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HINTS,
    AcousticCheck,
    HintAids,
    HintCard,
    WordListHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.distractors import (
    WORDS,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import PromptedStt

_POUNCE = ("p", "aʊ", "n", "s")
_NOISE = ("w", "k")
#: The model's own words for a take nobody spoke in.
_SILENT = ("", "Thank you.")


def _hint(expected="pounce", language="en", heard=_POUNCE, sounds=True, scores=None):
    """The level on one card whose take holds the sounds ``heard``; every candidate is read as
    "pounce" sounds, scored by ``scores`` (else unlikely)."""

    def sheet(audio, candidates, lang):
        return ScoreSheet(
            tuple((scores or {}).get(c, -9.0) for c in candidates),
            tuple(_POUNCE for _ in candidates),
            tuple(heard),
            "espeak-ipa",
        )

    def scorer(audio, candidates, lang):
        return [(scores or {}).get(c, -9.0) for c in candidates]

    card = HintCard(expected=expected, language=language, by_sounds=sounds)
    aids = HintAids(sheet=sheet) if sounds else HintAids(scorer=scorer)
    return WordListHint(card, aids)


def _stt(told, untold="Pounds.", confidence=0.9):
    return PromptedStt(Transcript(untold, 0.5), Transcript(told, confidence))


def _listed(hint):
    return hint.prompt().text.rstrip(".").split(", ")


class TestThePrompt:
    def test_the_answer_is_second_among_three_common_words(self):
        first = _hint().prompt()
        words = _listed(_hint())

        assert words[:2] == ["done", "pounce"] and len(words) == 5
        assert set(words[2:]) <= set(WORDS)
        assert first.text.endswith(".") and first.note is None
        assert first == _hint().prompt()

    def test_every_accepted_answer_is_listed_and_none_is_a_common_word(self):
        words = _listed(_hint("leap\ntiger"))

        assert words[:3] == ["done", "leap", "tiger"] and words.count("tiger") == 1
        assert len(words) == 6

    def test_an_answer_that_is_the_first_word_is_named_once(self):
        assert _listed(_hint("done")).count("done") == 1

    @pytest.mark.parametrize(
        ("expected", "language", "why"),
        [
            ("pay off", "en", "not one word"),
            ("nhảy", "vi", "English only"),
            ("\n".join(f"word{n:03}" for n in range(80)), "en", "too long"),
        ],
    )
    def test_what_it_cannot_list_is_heard_as_the_acoustic_check(
        self, expected, language, why
    ):
        hint = _hint(expected, language)
        plain = AcousticCheck(hint.card, hint.aids)

        hearing = hint.transcribe(_stt("never"), b"wav", language=language)
        checked = plain.transcribe(_stt("never"), b"wav", language=language)

        assert hearing.prompt == "" and why in hearing.note
        assert hearing.transcript == checked.transcript
        assert checked.note is None or str(checked.note) in hearing.note

    def test_a_card_without_an_answer_sends_nothing_and_says_nothing(self):
        built = _hint("").prompt()
        assert built.text == "" and built.note is None


class TestTheCheckAfterIt:
    def test_the_answer_heard_with_the_prompt_is_kept(self):
        hint, stt = _hint(), _stt("Pounce.")

        hearing = hint.transcribe(stt, b"wav", language="en")

        assert hearing.transcript.text == "Pounce." and hearing.note is None
        assert stt.heard == [hint.prompt().text] == [hearing.prompt]

    def test_a_near_miss_is_weighed_as_by_the_acoustic_check(self):
        hint = _hint(scores={"Pounds.": -2.0, "Pounce.": -0.8})

        hearing = hint.transcribe(_stt("Pounds."), b"wav", language="en")

        assert hearing.transcript.text == "Pounce."
        assert hearing.acceptance.heard == "Pounds."
        assert hearing.prompt == hint.prompt().text

    def test_a_model_that_reads_no_prompt_hears_as_the_acoustic_check(self):
        scores = {"Pounds.": -2.0, "Pounce.": -0.8}
        hint = _hint(scores=scores)
        plain = AcousticCheck(hint.card, hint.aids)
        same = _stt("Pounds.", "Pounds.")

        assert (
            hint.transcribe(same, b"wav").transcript.text
            == plain.transcribe(same, b"wav").transcript.text
            == "Pounce."
        )


class TestSilence:
    """The danger of an answer in the prompt: the model writes the prompt back over a take
    nobody spoke in."""

    @pytest.mark.parametrize("sounds", [True, False], ids=["by sounds", "by words"])
    @pytest.mark.parametrize("untold", _SILENT)
    @pytest.mark.parametrize("words", [2, 3, 5], ids=["cut", "shorter", "whole"])
    def test_the_list_written_back_is_nobody_spoke(self, words, untold, sounds):
        hint = _hint(heard=(), sounds=sounds)
        echoed = ", ".join(_listed(hint)[:words]).capitalize() + "."
        stt = _stt(echoed, untold)

        hearing = hint.transcribe(stt, b"wav", language="en")

        assert hearing.transcript.text == "" and hearing.acceptance is None
        assert stt.heard == [hint.prompt().text, ""]

    @pytest.mark.parametrize("sounds", [True, False], ids=["by sounds", "by words"])
    @pytest.mark.parametrize("untold", _SILENT)
    @pytest.mark.parametrize("told", ["Pounce.", "pounce, pounce"])
    def test_only_the_answer_written_back_is_nobody_spoke_too(
        self, told, untold, sounds
    ):
        for heard in ((), _NOISE):
            hint = _hint(heard=heard, sounds=sounds)
            hearing = hint.transcribe(_stt(told, untold), b"wav", language="en")
            assert hearing.transcript.text == ""

    def test_one_other_word_of_the_list_is_heard_again_untold(self):
        hint = _hint()
        other = _listed(hint)[-1]
        stt = _stt(f"Pounce, {other}.", "Pounce.")

        assert hint.transcribe(stt, b"wav").transcript.text == "Pounce."
        assert stt.heard == [hint.prompt().text, ""]

    def test_a_faint_result_heard_again_as_a_sign_off_is_nobody_spoke(self):
        for sounds in (True, False):
            hint = _hint(heard=(), sounds=sounds)
            hearing = hint.transcribe(_stt("", "Thank you.", 0.0), b"wav")
            assert hearing.transcript.text == ""


class TestWhatItLacks:
    def test_each_missing_thing_is_named(self):
        def lacks(hint, model="whisper-base"):
            return hint.missing(model)

        assert lacks(_hint("pay off")).startswith("Missing: a one-word answer.")
        assert lacks(_hint(language="vi")).startswith("Missing: an English answer.")
        assert lacks(_hint(), "parakeet-tdt-0.6b-v2").startswith("parakeet")
        assert lacks(WordListHint(HintCard("pounce"))).startswith(
            "Missing: a Scoring model."
        )
        assert lacks(_hint(sounds=False)) is None

    def test_the_stored_level_builds_it(self):
        assert isinstance(HINTS.build("word_list", HintCard("pounce")), WordListHint)
