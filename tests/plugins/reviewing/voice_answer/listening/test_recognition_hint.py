"""The prompt that biases recognition toward a card's expected answer (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition_hint import (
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
