"""The prompt that biases recognition toward a card's expected answer, and every setting of it."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.stt.base import STTProvider, Transcript
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    ANSWER,
    MAX_SENTENCE_PROMPT_CHARS,
    MAX_WORD_PROMPT_CHARS,
    SENTENCE,
    RecognitionHint,
)

SURF = "English vocabulary practice. Expected answer: surf."
SENTENCE_ANSWER = "Training pays off in the long run."


def _hint(expected="surf", fields=None, language="en", **settings) -> RecognitionHint:
    return RecognitionHint.for_card(
        VoiceAnswerSettings(**settings), expected, fields or {}, language
    )


class TestAWord:
    def test_names_the_word_and_the_cards_example_by_default(self):
        hint = _hint(fields={"Front": "surf", "Example": "They <b>surf</b> at dawn."})

        assert hint.prompt == f"{SURF} Example: They surf at dawn."

    def test_without_an_example_it_is_the_frame_and_the_word(self):
        assert _hint(fields={"Front": "surf"}).prompt == SURF

    def test_answer_only_leaves_the_example_out(self):
        hint = _hint(fields={"Example": "They surf."}, recognition_content=ANSWER)

        assert hint.prompt == SURF

    def test_no_language_set_drops_it_from_the_frame(self):
        assert _hint(language="").prompt == (
            "Vocabulary practice. Expected answer: surf."
        )

    def test_a_cloze_example_reads_as_its_sentence(self):
        hint = _hint(fields={"Context sentence": "They {{c1::surf::verb}} at dawn."})

        assert hint.example == "They surf at dawn."

    def test_an_example_that_is_the_answer_itself_is_not_an_example(self):
        hint = _hint(fields={"Sentence": "Surf", "Example": "Surf's up."})

        assert hint.example == "Surf's up."

    def test_a_long_example_is_cut_at_a_word_to_fit(self):
        example = " ".join(["They surf the long waves at dawn"] * 20)

        prompt = _hint(fields={"Example": example}).prompt

        assert len(prompt) <= MAX_WORD_PROMPT_CHARS
        assert prompt.startswith(f"{SURF} Example: They surf")
        assert example.startswith(prompt.split("Example: ", 1)[1])

    def test_an_unknown_content_from_a_newer_build_reads_as_the_default(self):
        hint = _hint(fields={"Example": "We surf."}, recognition_content="phonemes")

        assert hint.prompt == f"{SURF} Example: We surf."

    def test_the_summary_names_the_word_only(self):
        hint = _hint(fields={"Example": "My private sentence."})

        assert hint.summary == "expected 'surf', with an example"


class TestTheTemplate:
    def test_its_placeholders_are_filled(self):
        hint = _hint(
            fields={"Example": "We surf."},
            recognition_template="Say {answer} ({language}). {example} {other}",
        )

        assert hint.prompt == "Say surf (English). Example: We surf. {other}"

    def test_a_blank_template_is_the_default(self):
        assert _hint(recognition_template="   ").prompt == SURF

    def test_the_default_offers_a_reset(self):
        from omnia.core.components.config.schema import schema_from_model

        (row,) = [
            f
            for f in schema_from_model(VoiceAnswerSettings)
            if f.key == "recognition_template"
        ]
        assert row.resettable and row.default == (
            "{language} vocabulary practice. Expected answer: {answer}. {example}"
        )


class TestASentence:
    def test_by_default_a_sentence_answer_is_sent_no_prompt(self):
        assert _hint(SENTENCE_ANSWER).prompt == ""

    def test_with_whole_sentences_on_the_sentence_is_the_context(self):
        hint = _hint(
            SENTENCE_ANSWER,
            {"Example": "Not used for a sentence."},
            recognition_content=SENTENCE,
        )

        assert hint.prompt == (
            "English vocabulary practice. Expected answer: Training pays off in the "
            "long run."
        )

    def test_a_long_answer_is_cut_at_a_word_within_whispers_prompt(self):
        answer = " ".join(f"point{n}" for n in range(200))

        prompt = _hint(answer, recognition_content=SENTENCE).prompt

        assert len(prompt) <= MAX_SENTENCE_PROMPT_CHARS
        said = prompt.split("Expected answer: ", 1)[1].rstrip(".")
        assert answer.startswith(said + " ")

    def test_the_summary_never_logs_the_sentence(self):
        hint = _hint("My private answer goes here today.", recognition_content=SENTENCE)

        assert hint.summary == "a sentence answer of 6 words"


class TestNothingToName:
    def test_no_expected_answer_is_no_prompt(self):
        hint = _hint("  ", {"Example": "They surf."})

        assert (hint.prompt, hint.summary) == ("", "none")

    def test_bias_off_sends_nothing_anywhere(self):
        hint = _hint(fields={"Example": "We surf."}, bias_recognition=False)

        assert (hint.prompt, hint.check_prompt("x")) == ("", "")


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

        assert _hint().transcribe(stt, b"a") == (Transcript("Surf.", 0.75), SURF)
        assert stt.heard == [SURF]

    def test_an_empty_prompted_transcript_is_heard_again_plainly(self, caplog):
        stt = _Stt(Transcript("Staroff", 0.507), Transcript("", 0.032))

        with caplog.at_level("INFO"):
            heard = _hint().transcribe(stt, b"a", language="en")

        assert heard == (Transcript("Staroff", 0.507), "")
        assert stt.heard == [SURF, ""]
        assert "kept the plain one" in caplog.text
        assert "Staroff" not in caplog.text

    def test_a_prompted_transcript_below_the_floor_loses_to_a_surer_plain_one(self):
        stt = _Stt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.07))

        assert _hint().transcribe(stt, b"a") == (Transcript("Stove.", 0.43), "")

    @pytest.mark.parametrize("floor, retried", [(0.3, True), (0.2, False)])
    def test_the_floor_is_the_settings(self, floor, retried):
        stt = _Stt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.25))

        _hint(recognition_floor=floor).transcribe(stt, b"a")

        assert stt.heard == ([SURF, ""] if retried else [SURF])

    def test_retry_off_keeps_even_an_empty_prompted_transcript(self):
        stt = _Stt(Transcript("Staroff", 0.5), Transcript("", 0.03))

        heard = _hint(recognition_retry=False).transcribe(stt, b"a")

        assert heard == (Transcript("", 0.03), SURF) and stt.heard == [SURF]

    def test_a_weak_prompted_transcript_beats_an_empty_plain_one(self, caplog):
        stt = _Stt(Transcript("  ", 0.9), Transcript("Surf.", 0.1))

        with caplog.at_level("INFO"):
            heard = _hint().transcribe(stt, b"a")

        assert heard == (Transcript("Surf.", 0.1), SURF)
        assert "kept the prompted one" in caplog.text

    def test_without_a_prompt_it_is_heard_once_plainly(self):
        stt = _Stt(Transcript("", 0.0), Transcript("never", 1.0))

        assert RecognitionHint().transcribe(stt, b"a") == (Transcript("", 0.0), "")
        assert stt.heard == [""]


class TestScope:
    def test_out_of_grading_scope_grading_hears_plainly(self):
        stt = _Stt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.75))
        hint = _hint(recognition_in_grading=False)

        assert hint.transcribe(stt, b"a") == (Transcript("Stove.", 0.43), "")
        assert hint.summary == "none"

    def test_the_check_gets_what_grading_was_heard_with(self):
        assert _hint().check_prompt(SURF) == SURF
        # Grading's retry kept the plain transcript: so does the check.
        assert _hint().check_prompt("") == ""

    def test_the_check_is_prompted_even_when_grading_is_not(self):
        assert _hint(recognition_in_grading=False).check_prompt("") == SURF

    def test_out_of_the_checks_scope_the_check_is_sent_nothing(self):
        assert _hint(recognition_in_check=False).check_prompt(SURF) == ""
