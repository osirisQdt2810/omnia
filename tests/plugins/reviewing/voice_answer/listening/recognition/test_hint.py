"""The hint interface: one take heard with a level's prompt, its fixed retry, the check's prompt
and the log line (through Full and Off, the two plainest levels)."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HINTS,
    AnswerHint,
    Hearing,
    HintCard,
    NoHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    MAX_PROMPT_CHARS,
    answer_prompt,
    fit,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import PromptedStt

SURF = "surf."


def _full(expected="surf", language="en") -> AnswerHint:
    return AnswerHint(HintCard(expected=expected, language=language))


class TestTheAnswerAsAPrompt:
    def test_a_word_is_sent_as_itself_with_no_frame(self):
        assert _full().prompt().text == SURF

    def test_a_sentence_is_sent_whole_as_written(self):
        assert _full("Training pays off in the long run.").prompt().text == (
            "Training pays off in the long run."
        )

    def test_several_accepted_answers_are_sent_together(self):
        assert _full("leap\nspring!").prompt().text == "leap, spring."

    def test_line_breaks_inside_an_answer_read_as_one_line(self):
        assert answer_prompt(["knitting\n  needle"]) == "knitting needle."

    def test_a_long_answer_is_cut_at_a_word_within_whispers_prompt(self):
        answer = " ".join(f"point{n}" for n in range(200))

        prompt = _full(answer).prompt().text

        assert len(prompt) <= MAX_PROMPT_CHARS
        assert answer.startswith(prompt.rstrip(".") + " ")

    def test_the_cap_is_450_characters_and_a_word_never_splits(self):
        assert MAX_PROMPT_CHARS == 450
        assert fit("alpha beta gamma", 12) == "alpha beta"
        assert fit("alpha", 0) == ""

    def test_no_answer_is_no_prompt(self):
        assert _full("  ").prompt().text == ""


class TestTheLogAndTheCheck:
    def test_the_summary_names_the_level_and_a_word(self):
        assert _full().summary == "full, expected 'surf'"

    def test_the_summary_never_logs_a_sentence(self):
        assert _full("My private answer goes here today.").summary == (
            "full, a sentence answer of 6 words"
        )

    def test_the_check_is_sent_the_answer_whatever_the_level(self):
        hint = NoHint(HintCard(expected="surf"))

        assert (hint.prompt().text, hint.check_prompt) == ("", SURF)


class TestTranscribe:
    def test_a_sure_prompted_transcript_is_kept_without_a_retry(self):
        stt = PromptedStt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.75))

        assert _full().transcribe(stt, b"a") == Hearing(Transcript("Surf.", 0.75), SURF)
        assert stt.heard == [SURF]

    def test_an_empty_prompted_transcript_is_heard_again_plainly(self, caplog):
        stt = PromptedStt(Transcript("Staroff", 0.507), Transcript("", 0.032))

        with caplog.at_level("INFO"):
            heard = _full().transcribe(stt, b"a", language="en")

        assert heard.transcript == Transcript("Staroff", 0.507)
        assert stt.heard == [SURF, ""]
        assert "kept the plain one" in caplog.text
        assert "Staroff" not in caplog.text

    def test_a_prompted_transcript_below_15_percent_loses_to_a_surer_plain_one(self):
        stt = PromptedStt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.14))

        assert _full().transcribe(stt, b"a").transcript == Transcript("Stove.", 0.43)
        assert stt.heard == [SURF, ""]

    def test_a_prompted_transcript_at_15_percent_is_kept(self):
        stt = PromptedStt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.15))

        assert _full().transcribe(stt, b"a").transcript == Transcript("Surf.", 0.15)
        assert stt.heard == [SURF]

    def test_a_weak_prompted_transcript_beats_an_empty_plain_one(self, caplog):
        stt = PromptedStt(Transcript("  ", 0.9), Transcript("Surf.", 0.1))

        with caplog.at_level("INFO"):
            heard = _full().transcribe(stt, b"a")

        assert heard.transcript == Transcript("Surf.", 0.1)
        assert "kept the prompted one" in caplog.text

    def test_off_hears_once_plainly(self):
        stt = PromptedStt(Transcript("Stove.", 0.43), Transcript("never", 1.0))

        heard = NoHint(HintCard(expected="surf")).transcribe(stt, b"a")

        assert heard == Hearing(Transcript("Stove.", 0.43))
        assert stt.heard == [""]


class TestWhatALevelLacks:
    """``missing``: what a level lacks on a card, named in one line, without asking a server
    (Fit to the answer's red line under its picker)."""

    @staticmethod
    def _missing(level, card=None, aids=None, model="whisper-base"):
        card = card or HintCard(expected="pounce", language="en", context="To jump.")
        return HINTS.build(level, card, aids).missing(model)

    def test_off_never_lacks_anything(self):
        assert self._missing("off", HintCard()) is None

    def test_a_level_needs_an_answer(self):
        assert "no expected answer" in self._missing("full", HintCard())

    def test_a_prompted_level_needs_a_model_that_reads_one(self):
        for level in ("light", "lead_in", "sound_alikes", "full"):
            line = self._missing(level, model="parakeet-tdt-0.6b-v2")
            assert line.startswith("parakeet-tdt-0.6b-v2 reads no prompt"), level
        # The acoustic check sends none: the model does not matter to it.
        assert "prompt" not in str(self._missing("acoustic", model="parakeet"))

    def test_full_with_an_answer_and_a_whisper_model_lacks_nothing(self):
        assert self._missing("full") is None
