"""The prompt that biases recognition toward a card's expected answer, and its fixed retry."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    MAX_PROMPT_CHARS,
    RecognitionHint,
)

SURF = "English vocabulary practice. Expected answer: surf."
SENTENCE_ANSWER = "Training pays off in the long run."


def _hint(expected="surf", language="en", **settings) -> RecognitionHint:
    return RecognitionHint.for_card(VoiceAnswerSettings(**settings), expected, language)


class TestTheExactPromptSent:
    def test_a_word_is_named_alone_in_the_fixed_frame(self):
        assert _hint().prompt == SURF

    def test_no_language_set_drops_it_from_the_frame(self):
        assert _hint(language="").prompt == (
            "Vocabulary practice. Expected answer: surf."
        )

    def test_a_sentence_answer_is_sent_whole_too(self):
        assert _hint(SENTENCE_ANSWER).prompt == (
            "English vocabulary practice. Expected answer: Training pays off in the "
            "long run."
        )

    def test_line_breaks_in_the_answer_read_as_one_line(self):
        assert _hint("knitting\n  needle").prompt == (
            "English vocabulary practice. Expected answer: knitting needle."
        )

    def test_a_long_answer_is_cut_at_a_word_within_whispers_prompt(self):
        answer = " ".join(f"point{n}" for n in range(200))

        prompt = _hint(answer).prompt

        assert len(prompt) <= MAX_PROMPT_CHARS
        said = prompt.split("Expected answer: ", 1)[1].rstrip(".")
        assert answer.startswith(said + " ")

    def test_the_cap_is_450_characters(self):
        assert MAX_PROMPT_CHARS == 450


class TestTheLog:
    def test_the_summary_names_a_word(self):
        assert _hint().summary == "expected 'surf'"

    def test_the_summary_never_logs_a_sentence(self):
        assert _hint("My private answer goes here today.").summary == (
            "a sentence answer of 6 words"
        )


class TestNothingToName:
    def test_no_expected_answer_is_no_prompt(self):
        hint = _hint("  ")

        assert (hint.prompt, hint.summary) == ("", "none")

    def test_bias_off_keeps_the_prompt_for_the_check_but_grading_sends_none(self):
        hint = _hint(bias_recognition=False)

        assert (hint.prompt, hint.summary) == (SURF, "none")


class _Stt(STTProvider):
    """Hears ``plain`` without a prompt and ``prompted`` with one."""

    name = "fake"

    def __init__(self, plain: Transcript, prompted: Transcript, prompt: str = ""):
        self.plain, self.prompted, self.prompt = plain, prompted, prompt
        self.heard: list[str] = []

    def with_prompt(self, prompt: str) -> STTProvider:
        twin = _Stt(self.plain, self.prompted, prompt)
        twin.heard = self.heard
        return twin

    def transcribe(self, audio, *, mime="audio/wav", language=""):
        self.heard.append(self.prompt)
        return self.prompted if self.prompt else self.plain


class TestTranscribe:
    def test_a_sure_prompted_transcript_is_kept_without_a_retry(self):
        stt = _Stt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.75))

        assert _hint().transcribe(stt, b"a") == Transcript("Surf.", 0.75)
        assert stt.heard == [SURF]

    def test_an_empty_prompted_transcript_is_heard_again_plainly(self, caplog):
        stt = _Stt(Transcript("Staroff", 0.507), Transcript("", 0.032))

        with caplog.at_level("INFO"):
            heard = _hint().transcribe(stt, b"a", language="en")

        assert heard == Transcript("Staroff", 0.507)
        assert stt.heard == [SURF, ""]
        assert "kept the plain one" in caplog.text
        assert "Staroff" not in caplog.text

    def test_a_prompted_transcript_below_15_percent_loses_to_a_surer_plain_one(self):
        stt = _Stt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.14))

        assert _hint().transcribe(stt, b"a") == Transcript("Stove.", 0.43)
        assert stt.heard == [SURF, ""]

    def test_a_prompted_transcript_at_15_percent_is_kept(self):
        stt = _Stt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.15))

        assert _hint().transcribe(stt, b"a") == Transcript("Surf.", 0.15)
        assert stt.heard == [SURF]

    def test_a_weak_prompted_transcript_beats_an_empty_plain_one(self, caplog):
        stt = _Stt(Transcript("  ", 0.9), Transcript("Surf.", 0.1))

        with caplog.at_level("INFO"):
            heard = _hint().transcribe(stt, b"a")

        assert heard == Transcript("Surf.", 0.1)
        assert "kept the prompted one" in caplog.text

    def test_without_a_prompt_it_is_heard_once_plainly(self):
        stt = _Stt(Transcript("", 0.0), Transcript("never", 1.0))

        assert RecognitionHint().transcribe(stt, b"a") == Transcript("", 0.0)
        assert stt.heard == [""]

    def test_bias_off_grading_hears_plainly(self):
        stt = _Stt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.75))

        assert _hint(bias_recognition=False).transcribe(stt, b"a") == Transcript(
            "Stove.", 0.43
        )
        assert stt.heard == [""]
