"""``feedback/fit/report``: Fit to the answer as a card draws it, every word worded (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.stt.phonemes import (
    PhonemeTranscript,
    TimedPhoneme,
    WordPhonemes,
)
from omnia.core.intelligence.speech.pronunciation.phonemes import SoundComparison
from omnia.plugins.reviewing.voice_answer.feedback.fit import FitMeter, FitReport
from omnia.plugins.reviewing.voice_answer.feedback.fit.report import (
    BANDS,
    FAILED,
    NO_SCORER,
    TITLE,
    WEIGHING,
)


class TestBands:
    @pytest.mark.parametrize(
        ("ratio", "band"),
        [
            (1.0, "right"),
            (0.8, "right"),
            (0.79, "close"),
            (0.5, "close"),
            (0.49, "else"),
        ],
    )
    def test_eighty_and_fifty_percent_split_the_bands(self, ratio, band):
        assert FitReport.band(ratio) == band

    def test_not_heard_is_something_else(self):
        assert FitReport.band(None) == "else"

    def test_every_word_is_a_pair(self):
        assert all(text.vi for text in (*BANDS.values(), TITLE, NO_SCORER, WEIGHING))
        assert FAILED.vi


class TestAMeter:
    def test_a_close_word_names_its_competitor_and_marks_what_differs(self):
        drawn = FitReport().meter(FitMeter("pounce", "Pounds.", 0.63))
        assert (drawn["percent"], drawn["band"]) == (63, "close")
        assert drawn["band_label"] == "Close — check the highlighted sound"
        assert drawn["line"] == "Your audio fits “pounce” 63% as well as “Pounds”."
        assert drawn["parts"] == [
            {"text": "poun", "mark": False},
            {"text": "ce", "mark": True},
        ]
        assert drawn["sound"] is None

    def test_a_word_said_as_is_sounds_right_with_nothing_marked(self):
        drawn = FitReport().meter(FitMeter("pounce", ratio=1.0))
        assert (drawn["percent"], drawn["band"], drawn["parts"]) == (100, "right", [])
        assert drawn["line"] == "Heard as “pounce”."

    def test_a_better_fit_than_what_was_heard_says_at_least_as_well(self):
        drawn = FitReport().meter(FitMeter("pounce", "Pounds.", 1.0))
        assert drawn["line"] == "Your audio fits “pounce” at least as well as “Pounds”."

    def test_a_phrase_not_heard_has_no_share(self):
        drawn = FitReport().meter(FitMeter("p99", phrase=True))
        assert (drawn["percent"], drawn["band"]) == (None, "else")
        assert drawn["line"] == "“p99” was not heard in your take."

    def test_a_whole_sentence_is_the_answer_not_quoted(self):
        answer = "I wake up at seven and have breakfast."
        drawn = FitReport().meter(
            FitMeter(answer, "I wake up at seven and eat it.", 0.3)
        )
        assert drawn["line"] == (
            "Your audio fits the answer 30% as well as what was heard."
        )
        assert drawn["parts"] == [{"text": answer, "mark": False}]

    def test_in_sounds_mode_the_first_sound_heard_otherwise_is_named(self):
        transcript = PhonemeTranscript(
            tuple(TimedPhoneme(s) for s in ["p", "aʊ", "n", "d", "z"]),
            (WordPhonemes("pounce", ("p", "aʊ", "n", "s")),),
            "espeak-ipa",
            model="w2v",
        )
        sounds = SoundComparison().compare(transcript)
        drawn = FitReport().meter(FitMeter("pounce", "Pounds.", 0.63), sounds)
        assert drawn["sound"]["ipa"].startswith("/") and drawn["sound"]["line"]


class TestTheBlock:
    def test_meters_under_the_title(self):
        block = FitReport().block([FitMeter("pounce", ratio=1.0)])
        assert block["title"] == "Fit to the answer" and len(block["meters"]) == 1
        assert (block["hint"], block["status"], block["error"]) == ("", "", "")

    def test_no_scoring_model_is_one_line_saying_where_to_choose_one(self):
        block = FitReport().no_scorer()
        assert (
            block["meters"] == []
            and "Listening & recognition → Scoring model" in block["hint"]
        )

    def test_on_its_way_and_failed_say_so(self):
        assert (
            FitReport().weighing()["status"]
            == "Weighing your audio against the answer…"
        )
        assert FitReport().failed("server down")["error"] == (
            "Fit to the answer could not be weighed: server down"
        )

    def test_the_title_names_the_scoring_method_in_use(self):
        from omnia.core.language.i18n import Text

        report = FitReport(Text("By sounds (phoneme model)", "Theo âm (model nghe âm)"))

        assert (
            report.block([])["title"] == "Fit to the answer · By sounds (phoneme model)"
        )
        assert report.no_scorer()["title"] == report.block([])["title"]


class TestMarks:
    @staticmethod
    def _marked(target: str, heard: str) -> list[str]:
        parts = FitReport.parts(FitMeter(target, heard, 0.6))
        return [part["text"] for part in parts if part["mark"]]

    def test_a_word_heard_as_another_word_is_marked_whole(self):
        assert self._marked("have breakfast", "eat breakfast.") == ["have"]

    def test_inside_a_like_word_only_its_letters(self):
        assert self._marked("pounce", "Pounds.") == ["ce"]

    def test_the_pieces_join_back_to_the_target(self):
        parts = FitReport.parts(FitMeter("take the bus", "take a bus", 0.6))
        assert "".join(part["text"] for part in parts) == "take the bus"
