"""Acoustic check: heard untold, then scored; the answer accepted when the audio fits it."""

from __future__ import annotations

from typing import ClassVar

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.hearing import ScoreSheet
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
    assert hearing.note == (
        "Heard: “Pounds.” → Acoustic check: “Pounce.” Reason: your audio fits it 63%, "
        "as well as what was heard."
    )


def test_below_the_ratio_what_was_heard_is_kept():
    hearing = _check(ratio=0.8)[0].transcribe(
        PromptedStt(Transcript("Pounds.", 0.38), Transcript("", 0)), b"wav"
    )
    assert hearing.transcript.text == "Pounds." and hearing.acceptance is None
    assert hearing.note == (
        "Heard: “Pounds.” → Acoustic check: kept “Pounds.” Reason: your audio fits the "
        "answer only 63% as well as what was heard (80% needed)."
    )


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


class TestBySounds:
    """Scoring method By sounds: the phoneme model's scores, under the same ratio rule."""

    @staticmethod
    def _sheet(
        scores,
        heard=("p", "aʊ", "n", "s"),
        inventory="espeak-ipa",
        calls=None,
        phonemes=None,
    ):
        """A sounds model's sheet; each candidate's phonemes are ``phonemes[text]``, else
        what was heard (a candidate the take's sounds fit)."""

        def sheet(audio, candidates, language):
            if calls is not None:
                calls.append(list(candidates))
            return ScoreSheet(
                tuple(scores.get(c, -9.0) for c in candidates),
                tuple((phonemes or {}).get(c, heard) for c in candidates),
                heard if inventory else (),
                inventory,
            )

        return sheet

    def _hear(self, scores, ratio=0.85, expected="pounce", said="Pounds.", **sheet):
        hint = AcousticCheck(
            HintCard(
                expected=expected, language="en", accept_ratio=ratio, by_sounds=True
            ),
            HintAids(sheet=self._sheet(scores, **sheet)),
        )
        stt = PromptedStt(Transcript(said, 0.38, "en"), Transcript("never", 1.0))
        return hint.transcribe(stt, b"wav", language="en")

    def test_a_long_answer_is_never_accepted_for_a_short_word_heard(self):
        # Seen in a retry: "D'oh." /d oʊ/ passed as "Dolphin." on the mean per phoneme.
        hearing = self._hear(
            {"D'oh.": -1.30, "Dolphin.": -1.25},
            expected="dolphin",
            said="D'oh.",
            heard=("d", "oʊ"),
            phonemes={"Dolphin.": ("d", "ɑ", "l", "f", "ɪ", "n")},
        )

        assert hearing.transcript.text == "D'oh." and hearing.acceptance is None

    def test_a_heard_text_without_phonemes_is_kept(self):
        # The real cause of "D'oh." → "Dolphin.": the G2P had no phonemes for "d'oh", so the
        # scorer gave it the floor (log 1e-10) and any answer looked 10^8 times likelier.
        hearing = self._hear(
            {"D'oh.": -23.03, "Dolphin.": -3.0},
            expected="dolphin",
            said="D'oh.",
            heard=("d", "ɑ", "l", "f", "ɪ", "n"),
            phonemes={"D'oh.": (), "Dolphin.": ("d", "ɑ", "l", "f", "ɪ", "n")},
        )

        assert hearing.transcript.text == "D'oh." and hearing.acceptance is None

    def test_sounds_unlike_the_answers_are_never_accepted(self):
        # Seen in a retry: "So, so." /s oʊ s oʊ/ passed as "Swipe.".
        hearing = self._hear(
            {"So, so.": -1.10, "Swipe.": -1.05},
            expected="swipe",
            said="So, so.",
            heard=("s", "oʊ", "s", "oʊ"),
            phonemes={"Swipe.": ("s", "w", "aɪ", "p")},
        )

        assert hearing.transcript.text == "So, so." and hearing.acceptance is None

    #: "In so." for "ensue", as the phoneme model scored real takes of both.
    ENSUE: ClassVar = {"In so.": ("ɪ", "n", "s", "oʊ"), "Ensue.": ("ɛ", "n", "s", "uː")}

    def test_an_accents_vowels_do_not_cost_the_answer(self):
        # A British "ensue", heard /ɪ n s iː/ and 91% as likely: two vowels off, still it.
        hearing = self._hear(
            {"In so.": -1.7033, "Ensue.": -1.798},
            expected="ensue",
            said="In so.",
            heard=("ɪ", "n", "s", "iː"),
            phonemes=self.ENSUE,
        )

        assert hearing.transcript.text == "Ensue."

    def test_the_ratio_still_turns_the_other_word_down(self):
        # "in so" said: near enough to be weighed, 19% as likely.
        hearing = self._hear(
            {"In so.": -0.84, "Ensue.": -2.5},
            expected="ensue",
            said="In so.",
            heard=("ɪ", "n", "s", "oʊ"),
            phonemes=self.ENSUE,
        )

        assert hearing.transcript.text == "In so."
        assert "fit the answer only 19%" in hearing.note

    def test_a_refusal_by_the_sounds_says_so_and_no_percentage(self, caplog):
        with caplog.at_level("INFO"):
            hearing = self._hear(
                {"So, so.": -1.10, "Swipe.": -1.05},
                expected="swipe",
                said="So, so.",
                heard=("s", "oʊ", "s", "oʊ"),
                phonemes={"Swipe.": ("s", "w", "aɪ", "p")},
            )

        assert hearing.note == (
            "Heard: “So, so.” → Acoustic check: kept “So, so.” Reason: your sounds "
            "/s oʊ s oʊ/ are too far from the answer's /s w aɪ p/."
        )
        assert hearing.note.vi == (
            "Nghe được: “So, so.” → Kiểm tra âm học: giữ “So, so.” Lý do: âm của bạn "
            "/s oʊ s oʊ/ quá xa so với âm của đáp án /s w aɪ p/."
        )
        (line,) = [r.getMessage() for r in caplog.records if "by sounds" in r.msg]
        assert "'So, so.' is kept over 'Swipe.': its sounds are too far" in line
        assert "ratio 105% (85% needed), sounds 0.25 alike (0.60 needed)" in line
        assert "heard /s oʊ s oʊ/, the answer /s w aɪ p/" in line

    def test_a_refusal_by_the_ratio_is_logged_with_its_numbers(self, caplog):
        with caplog.at_level("INFO"):
            self._hear({"Pounds.": -0.28, "Pounce.": -1.08})

        (line,) = [r.getMessage() for r in caplog.records if "by sounds" in r.msg]
        assert "'Pounds.' is kept over 'Pounce.': too unlikely; ratio 45%" in line

    def test_an_answer_that_could_not_be_read_is_not_called_far(self):
        hearing = self._hear(
            {"Pounds.": -2.02, "Pounce.": -0.81},
            phonemes={"Pounds.": ("p", "aʊ", "n", "d", "z"), "Pounce.": ()},
        )

        assert hearing.transcript.text == "Pounds."
        assert "could not read your sounds or the answer's" in hearing.note

    def test_a_slip_of_the_speech_model_is_still_corrected(self):
        # "pounce" said right, written "Pounds.": the sounds heard are the answer's.
        hearing = self._hear(
            {"Pounds.": -2.02, "Pounce.": -0.81},
            heard=("p", "aʊ", "n", "s"),
            phonemes={"Pounce.": ("p", "aʊ", "n", "s")},
        )

        assert hearing.transcript.text == "Pounce."

    def test_an_answer_whose_phonemes_are_unknown_is_not_accepted(self):
        hearing = self._hear(
            {"Pounds.": -2.02, "Pounce.": -0.81}, phonemes={"Pounce.": ()}
        )

        assert hearing.transcript.text == "Pounds."

    def test_an_answer_likely_enough_replaces_what_was_heard(self):
        calls = []
        hearing = self._hear({"Pounds.": -2.02, "Pounce.": -0.81}, calls=calls)

        assert hearing.transcript.text == "Pounce."
        assert calls == [["Pounds.", "Pounce."]]
        assert (
            hearing.acceptance.by == "sounds" and hearing.acceptance.heard == "Pounds."
        )
        assert hearing.note == (
            "Heard: “Pounds.” → Acoustic check: “Pounce.” Reason: your sounds /p aʊ n s/ "
            "fit it 100%, as well as what was heard."
        )

    def test_what_was_heard_stays_when_it_is_more_than_1_over_r_as_likely(self):
        hearing = self._hear({"Pounds.": -0.28, "Pounce.": -1.08})

        assert hearing.transcript.text == "Pounds."
        assert hearing.acceptance is None
        assert hearing.note.startswith(
            "Heard: “Pounds.” → Acoustic check: kept “Pounds.”"
        )
        assert (
            "fit the answer only 45%" in hearing.note and "(85% needed)" in hearing.note
        )

    def test_the_ratio_decides_as_by_words(self):
        # e^(-1.0 - -0.9) ≈ 0.905: accepted at 85%, kept at 95%.
        scores = {"Pounds.": -0.9, "Pounce.": -1.0}
        assert self._hear(scores, ratio=0.85).transcript.text == "Pounce."
        assert self._hear(scores, ratio=0.95).transcript.text == "Pounds."

    @pytest.mark.parametrize("said", ["Thank you.", "Mm-hmm.", "Pounds."])
    def test_words_written_for_a_take_without_a_sound_are_no_answer(self, said):
        """Whisper writes "Thank you." for a breath: a wrong answer nobody gave."""
        own = {said: ("θ", "æ", "ŋ")}
        hearing = self._hear({said: -1.0}, said=said, heard=(), phonemes=own)

        assert hearing.transcript.text == "" and hearing.note is None
        assert hearing.acceptance is None

    @pytest.mark.parametrize(
        ("said", "heard", "kept"),
        [
            # A noise the phoneme model read as a few sounds, none of them the sign-off's.
            ("Thank you.", ("f", "i", "l"), ""),
            # Really said: it stays what was heard.
            ("Thank you.", ("θ", "æ", "ŋ", "k", "j", "uː"), "Thank you."),
            # Any other words stay, however far the sounds: that is a wrong answer.
            ("Pounds.", ("f", "i", "l"), "Pounds."),
        ],
    )
    def test_a_sign_off_nobody_said_is_no_answer(self, said, heard, kept):
        own = {"Thank you.": ("θ", "æ", "ŋ", "k", "j", "uː"), "Pounds.": ("p", "aʊ")}

        hearing = self._hear({said: -1.0}, said=said, heard=heard, phonemes=own)

        assert hearing.transcript.text == kept

    def test_the_answer_heard_as_a_sign_off_is_still_accepted(self):
        hearing = self._hear(
            {"Thank you.": -1.0, "Pounce.": -0.9},
            said="Thank you.",
            heard=("p", "aʊ", "n", "s"),
            phonemes={"Thank you.": ("θ", "æ", "ŋ", "k", "j", "uː")},
        )

        assert hearing.transcript.text == "Pounce."

    def test_a_transcript_that_says_the_answer_asks_the_phoneme_model_nothing(self):
        calls = []
        hint = AcousticCheck(
            HintCard(expected="pounce", language="en", by_sounds=True),
            HintAids(sheet=self._sheet({"Pounce.": 0.0}, calls=calls)),
        )
        stt = PromptedStt(Transcript("Pounce.", 0.9, "en"), Transcript("never", 1.0))

        hearing = hint.transcribe(stt, b"wav", language="en")

        # The same gate as by words (``AcousticCandidates.needed``): case and end mark folded.
        assert hearing.transcript.text == "Pounce." and hearing.note is None
        assert calls == []

    def test_an_older_server_or_no_model_says_why(self):
        old = self._hear({"Pounce.": 0.0}, inventory="")
        assert old.transcript.text == "Pounds." and "1.4 or newer" in old.note

        hint = AcousticCheck(HintCard(expected="pounce", by_sounds=True), HintAids())
        stt = PromptedStt(Transcript("Pounds.", 0.38), Transcript("", 0))
        assert "no Scoring model" in hint.transcribe(stt, b"wav").note


class TestALongAnswerWithoutKeyPhrases:
    """Answer "X Y Z T", said "X Y T", heard "X' Y T": the aligned stretch "X Y T" is accepted."""

    ANSWER = "Felt yes zebra then."
    SCORES = {
        "Fell yes then.": -1.0,
        "Felt yes zebra then.": -4.0,
        "Felt yes then.": -1.1,
    }

    def _stt(self):
        return PromptedStt(Transcript("Fell yes then.", 0.5, "en"), Transcript("", 0))

    def test_by_words(self):
        hint = AcousticCheck(
            HintCard(expected=self.ANSWER, language="en", accept_ratio=0.85),
            HintAids(
                scorer=lambda audio, texts, language: [self.SCORES[t] for t in texts]
            ),
        )
        hearing = hint.transcribe(self._stt(), b"wav", language="en")
        assert hearing.transcript.text == "Felt yes then."
        assert hearing.acceptance.phrases == ("Felt",)
        assert "“Felt”" in hearing.note

    def test_by_sounds(self):
        calls = []
        hint = AcousticCheck(
            HintCard(
                expected=self.ANSWER, language="en", accept_ratio=0.85, by_sounds=True
            ),
            HintAids(sheet=TestBySounds._sheet(self.SCORES, calls=calls)),
        )
        hearing = hint.transcribe(self._stt(), b"wav", language="en")
        assert calls == [list(self.SCORES)]
        assert hearing.transcript.text == "Felt yes then."
        assert hearing.acceptance.by == "sounds"
        assert "→ Acoustic check: “Felt yes then.” Reason" in hearing.note
