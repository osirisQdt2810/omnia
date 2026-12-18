"""The rows the diagnostic pages draw: bands, tips, comparisons, meta (pure)."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.provider import DetailedTranscript, TimedWord
from omnia.core.intelligence.speech.pronunciation import (
    DOUBTFUL,
    SURE,
    UNKNOWN,
    UNSURE,
    ConfidenceBands,
    SpeechPayload,
)


def _transcript(*words: TimedWord, **extra) -> DetailedTranscript:
    return DetailedTranscript(" ".join(w.text for w in words), tuple(words), **extra)


class TestConfidenceBands:
    def test_bands_by_probability(self):
        bands = ConfidenceBands()
        assert [bands.band(p) for p in (0.95, 0.8, 0.6, 0.49, None)] == [
            SURE,
            SURE,
            UNSURE,
            DOUBTFUL,
            UNKNOWN,
        ]

    def test_every_legend_label_names_its_marking_not_only_a_colour(self):
        assert "dotted" in ConfidenceBands.label(UNSURE)
        assert "wavy" in ConfidenceBands.label(DOUBTFUL)


class TestSpeechPayload:
    def test_a_word_row_carries_its_band_and_a_tip_with_percent_and_time(self):
        (row,) = SpeechPayload().words(
            _transcript(TimedWord("thought", 1.2, 1.55, 0.42))
        )
        assert row == {
            "text": "thought",
            "band": DOUBTFUL,
            "tip": "thought · 42% sure · 1.20–1.55 s",
            "diff": False,
            "sure": "42% sure",
        }

    def test_a_word_without_data_says_so_only_by_its_band(self):
        (row,) = SpeechPayload().words(_transcript(TimedWord("hello")))
        assert (row["band"], row["tip"], row["sure"]) == (UNKNOWN, "hello", "")

    def test_comparing_two_takes_marks_the_words_that_differ_on_each_side(self):
        small = _transcript(TimedWord("I"), TimedWord("taught"), TimedWord("so"))
        medium = _transcript(TimedWord("I"), TimedWord("thought"), TimedWord("so"))
        left, right = SpeechPayload().compared(small, medium)
        assert [row["diff"] for row in left] == [False, True, False]
        assert [row["diff"] for row in right] == [False, True, False]

    def test_alignment_rows_show_both_sides_and_say_what_is_missing(self):
        payload = SpeechPayload("en")
        heard = _transcript(
            TimedWord("pay", probability=0.9), TimedWord("of", probability=0.3)
        )
        rows = payload.alignment(payload.align("pay off now", heard))
        assert [(r["op"], r["expected"], r["heard"]) for r in rows] == [
            ("match", "pay", "pay"),
            ("sub", "off", "of"),
            ("miss", "now", ""),
        ]
        assert rows[1]["tip"] == "30% sure"
        assert rows[2]["tip"] == "not heard"

    def test_meta_names_the_model_language_length_and_time(self):
        line = SpeechPayload().meta(
            _transcript(
                TimedWord("hi"),
                model="small.en",
                language="en",
                duration=3.21,
                confidence=0.874,
            ),
            1.44,
        )
        assert line == (
            "model small.en · language en · 3.2 s of audio · confidence 87% · took 1.4 s"
        )

    def test_the_legend_lists_the_three_bands_surest_first(self):
        assert [row["band"] for row in SpeechPayload().legend()] == [
            SURE,
            UNSURE,
            DOUBTFUL,
        ]
