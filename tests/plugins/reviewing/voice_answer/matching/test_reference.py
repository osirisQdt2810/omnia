"""Transcript normalisation and reading the model answer out of a note (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.spoken_typing import (
    TranscriptCleaner,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import (
    AnswerFields,
    ModelAnswer,
    field_text,
    parse_field_list,
    split_phrases,
)


class TestTranscriptCleaner:
    def test_strips_the_final_full_stop_and_collapses_spaces(self):
        assert TranscriptCleaner().clean("  Necessary.  ") == "Necessary"
        assert TranscriptCleaner().clean("in   the\nlong run...") == "in the long run"

    def test_keeps_a_question_or_exclamation_mark(self):
        assert TranscriptCleaner().clean("How are you?") == "How are you?"
        assert TranscriptCleaner().clean("Watch out!") == "Watch out!"

    def test_keeps_inner_punctuation_and_case(self):
        assert TranscriptCleaner().clean("Well, it pays off.") == "Well, it pays off"

    def test_silence_is_empty(self):
        assert TranscriptCleaner().clean("  .  ") == ""

    def test_a_leading_ellipsis_from_far_away_goes(self):
        # Whisper on 19/12, the learner far from the microphone.
        assert TranscriptCleaner().clean("…. mat") == "mat"
        assert TranscriptCleaner().clean("… slipper") == "slipper"
        assert TranscriptCleaner().clean(" .... ... word") == "word"
        assert TranscriptCleaner().clean("….") == ""

    def test_the_point_of_a_number_stays(self):
        assert TranscriptCleaner().clean(".5 percent") == ".5 percent"
        assert TranscriptCleaner().clean("") == ""


class TestFieldText:
    def test_flattens_html_drops_sound_and_script(self):
        html = (
            "<div>It will <b>pay off</b>&nbsp;soon</div><br>[sound:a.mp3]"
            "<script>var x = 1;</script><style>.a{}</style>"
        )
        assert field_text(html) == "It will pay off soon"

    def test_keeps_line_breaks_as_lines(self):
        assert field_text("one<br>two<div>three</div>") == "one\ntwo\nthree"


class TestSplitPhrases:
    def test_splits_on_double_bar_and_lines_deduplicated(self):
        assert split_phrases(
            "pay off || in the long run<br>Pay off || - trade-off"
        ) == [
            "pay off",
            "in the long run",
            "trade-off",
        ]

    def test_empty_field_has_no_phrases(self):
        assert split_phrases("") == []


class TestAnswerFields:
    def test_joins_the_answer_fields_and_reads_the_phrases(self):
        fields = {
            "Front": "Why?",
            "Back": "It <i>pays off</i>.",
            "Say": "In the long run.",
            "KeyPhrases": "pay off || in the long run",
        }
        answer = AnswerFields(("Back", "Say"), "KeyPhrases").read(fields)
        assert answer == ModelAnswer(
            "It pays off.\nIn the long run.", ("pay off", "in the long run")
        )

    def test_missing_fields_are_skipped(self):
        answer = AnswerFields(("Answer", "Missing"), "Nope").read({"Answer": "Yes"})
        assert answer == ModelAnswer("Yes", ())
        assert not answer.is_empty()

    def test_nothing_to_compare_is_empty(self):
        assert AnswerFields().read({"Front": "x"}).is_empty()

    def test_field_lists_are_read_from_settings_text(self):
        assert parse_field_list(" Back , Say ,, ") == ("Back", "Say")
        assert parse_field_list(["Back", " "]) == ("Back",)
