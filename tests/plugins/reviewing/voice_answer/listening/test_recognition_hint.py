"""The prompt that biases recognition toward a card's expected answer (pure)."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.base import STTProvider, Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition_hint import (
    CONFIDENCE_FLOOR,
    MAX_SENTENCE_PROMPT_CHARS,
    MAX_WORD_PROMPT_CHARS,
    RecognitionHint,
)


class TestAWord:
    def test_names_the_word_and_the_cards_example(self):
        hint = RecognitionHint.for_card(
            "surf",
            {"Front": "surf", "Example": "They <b>surf</b> every morning."},
            "en",
        )

        assert hint.prompt == (
            "English vocabulary practice. Expected word: surf. "
            "Example: They surf every morning."
        )

    def test_without_an_example_it_is_the_frame_and_the_word(self):
        hint = RecognitionHint.for_card("surf", {"Front": "surf"}, "en")

        assert hint.prompt == "English vocabulary practice. Expected word: surf."

    def test_a_short_phrase_is_an_expected_answer(self):
        hint = RecognitionHint.for_card("pay off", {}, "en")

        assert hint.prompt == "English vocabulary practice. Expected answer: pay off."

    def test_no_language_set_leaves_the_frame_neutral(self):
        assert RecognitionHint.for_card("surf", {}).prompt == (
            "Vocabulary practice. Expected word: surf."
        )

    def test_a_cloze_example_reads_as_its_sentence(self):
        hint = RecognitionHint.for_card(
            "surf", {"Context sentence": "They {{c1::surf::verb}} at dawn."}, "en"
        )

        assert hint.example == "They surf at dawn."

    def test_an_example_that_is_the_answer_itself_is_not_an_example(self):
        hint = RecognitionHint.for_card(
            "surf", {"Sentence": "Surf", "Example": "Surf's up."}, "en"
        )

        assert hint.example == "Surf's up."

    def test_a_long_example_is_cut_at_a_word_to_fit(self):
        example = " ".join(["They surf the long waves at dawn"] * 20)

        prompt = RecognitionHint.for_card("surf", {"Example": example}, "en").prompt

        assert len(prompt) <= MAX_WORD_PROMPT_CHARS
        assert prompt.startswith(
            "English vocabulary practice. Expected word: surf. Example: They surf"
        )
        assert example.startswith(prompt.split("Example: ", 1)[1])
        assert not prompt.endswith(" ")

    def test_the_summary_names_the_word_only(self):
        hint = RecognitionHint.for_card(
            "surf", {"Example": "My private sentence."}, "en"
        )

        assert hint.summary == "expected 'surf', with an example"
        assert "private" not in hint.summary


class TestASentence:
    def test_the_sentence_itself_is_the_context(self):
        hint = RecognitionHint.for_card(
            "Training pays off in the long run.",
            {"Example": "Not used for a sentence."},
            "en",
        )

        assert hint.is_sentence
        assert hint.prompt == (
            "English vocabulary practice. Expected answer: Training pays off in the "
            "long run."
        )

    def test_answer_fields_on_several_lines_read_as_one(self):
        hint = RecognitionHint.for_card("Training pays off\nin the long run.", {}, "en")

        assert hint.prompt.endswith(
            "Expected answer: Training pays off in the long run."
        )

    def test_a_long_answer_is_cut_at_a_word_within_whispers_prompt(self):
        answer = " ".join(f"point{n}" for n in range(200))

        prompt = RecognitionHint.for_card(answer, {}, "en").prompt

        assert len(prompt) <= MAX_SENTENCE_PROMPT_CHARS
        said = prompt.split("Expected answer: ", 1)[1]
        assert answer.startswith(said + " ")

    def test_the_summary_never_logs_the_sentence(self):
        hint = RecognitionHint.for_card("My private answer goes here today.", {}, "en")

        assert hint.summary == "a sentence answer of 6 words"


class TestNothingToName:
    def test_no_expected_answer_is_no_prompt(self):
        hint = RecognitionHint.for_card("  ", {"Example": "They surf."}, "en")

        assert (hint.prompt, hint.summary) == ("", "none")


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


_HINT = RecognitionHint("surf", language="en")
_PROMPT = "English vocabulary practice. Expected word: surf."


class TestTranscribe:
    def test_a_sure_prompted_transcript_is_kept_without_a_retry(self):
        stt = _Stt(Transcript("Stove.", 0.43), Transcript("Surf.", 0.75))

        assert _HINT.transcribe(stt, b"a") == (Transcript("Surf.", 0.75), _PROMPT)
        assert stt.heard == [_PROMPT]

    def test_an_empty_prompted_transcript_is_heard_again_plainly(self, caplog):
        stt = _Stt(Transcript("Staroff", 0.507), Transcript("", 0.032))

        with caplog.at_level("INFO"):
            heard = _HINT.transcribe(stt, b"a", language="en")

        assert heard == (Transcript("Staroff", 0.507), "")
        assert stt.heard == [_PROMPT, ""]
        assert "kept the plain one" in caplog.text
        assert "Staroff" not in caplog.text

    def test_a_prompted_transcript_below_the_floor_loses_to_a_surer_plain_one(self):
        stt = _Stt(
            Transcript("Stove.", 0.43), Transcript("Surf.", CONFIDENCE_FLOOR / 2)
        )

        assert _HINT.transcribe(stt, b"a") == (Transcript("Stove.", 0.43), "")

    def test_a_weak_prompted_transcript_beats_an_empty_plain_one(self, caplog):
        stt = _Stt(Transcript("  ", 0.9), Transcript("Surf.", 0.1))

        with caplog.at_level("INFO"):
            heard = _HINT.transcribe(stt, b"a")

        assert heard == (Transcript("Surf.", 0.1), _PROMPT)
        assert "kept the prompted one" in caplog.text

    def test_without_a_prompt_it_is_heard_once_plainly(self):
        stt = _Stt(Transcript("", 0.0), Transcript("never", 1.0))

        assert RecognitionHint().transcribe(stt, b"a") == (Transcript("", 0.0), "")
        assert stt.heard == [""]
