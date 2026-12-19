"""``core/intelligence/speech/pronunciation/check/report``: one take's check, as both pages draw it (pure)."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.provider import DetailedTranscript, TimedWord
from omnia.core.intelligence.speech.pronunciation.check import (
    PANEL_LABELS,
    CheckReport,
    CheckState,
    Heard,
)

EXPECTED = "I thought so"


def _transcript(text: str, model: str = "small.en") -> DetailedTranscript:
    words = tuple(
        TimedWord(w, i * 0.3, i * 0.3 + 0.2, 0.3 if w == "taught" else 0.95)
        for i, w in enumerate(text.split())
    )
    return DetailedTranscript(text, words, 0.8, "en", model, 1.5)


class _Stt:
    model = "small.en"

    def __init__(self, text: str) -> None:
        self.text = text
        self.asked: list[tuple[str, str]] = []

    def transcribe_detailed(self, audio, *, mime="audio/wav", language=""):
        self.asked.append((mime, language))
        return _transcript(self.text, model="")


class TestHeard:
    def test_listen_transcribes_then_lines_the_expected_text_up(self):
        stt = _Stt("I taught so")
        heard = Heard.listen(
            stt, b"x", "audio/wav", language="en", expected=EXPECTED, model="small"
        )
        # The model asked for names the result when the reply names none.
        assert heard.model == "small"
        assert heard.alignment is not None and heard.alignment.matched == 2
        # Never biased with the expected text: only the language goes to the model.
        assert stt.asked == [("audio/wav", "en")]

    def test_nothing_expected_lines_nothing_up(self):
        heard = Heard(_transcript("I taught so"), None).against("")
        assert heard.alignment is None


class TestCheckState:
    def test_an_edited_expected_text_is_lined_up_again_everywhere(self):
        state = CheckState(
            expected="I thought so",
            take=Heard(_transcript("I taught so"), None).against("I thought so"),
            stronger=Heard(_transcript("I thought so"), None).against("I thought so"),
            earlier=[Heard(_transcript("I taught so"), None).against("I thought so")],
        )
        state.expected = "I taught so"
        state.realign()
        assert state.take.alignment.matched == 3
        assert state.stronger.alignment.matched == 2
        assert state.earlier[0].alignment.matched == 3

    def test_each_recheck_stacks_the_newest_first(self):
        state = CheckState()
        first = Heard(_transcript("I taught so", "medium"), None, "medium")
        second = Heard(_transcript("I thought so", "large"), None, "large")
        state.rechecked(first)
        state.rechecked(second)
        assert state.stronger is second and state.rechecks == [second, first]

    def test_the_spoken_language_is_the_set_one_else_the_detected_one(self):
        heard = Heard(_transcript("hi"), None)
        assert CheckState(language="vi", take=heard).spoken_language == "vi"
        assert CheckState(take=heard).spoken_language == "en"


class TestCheckReport:
    def _state(self, **extra) -> CheckState:
        take = Heard(_transcript("I taught so"), None, "small.en").against(EXPECTED)
        return CheckState(expected=EXPECTED, model="small.en", take=take, **extra)

    def test_the_payload_lines_up_scores_and_judges(self):
        payload = CheckReport().payload(self._state())
        assert payload["heard"]["model"] == "small.en"
        assert payload["expected"]["score"] == "✗ 2 of 3 words heard right"
        assert payload["expected"]["ok"] is False
        assert [(r["op"], r["expected"]) for r in payload["expected"]["rows"]][1] == (
            "sub",
            "thought",
        )
        (verdict,) = payload["verdicts"]
        assert (verdict["kind"], verdict["word"]) == ("unchecked", "thought")
        assert payload["recheck"] is None and payload["can_probe"] is True
        assert payload["rechecks"] == []

    def test_every_word_heard_right_is_an_ok_summary(self):
        take = Heard(_transcript(EXPECTED), None, "small.en").against(EXPECTED)
        state = CheckState(expected=EXPECTED, model="small.en", take=take)
        expected = CheckReport().payload(state)["expected"]
        assert (expected["score"], expected["ok"]) == (
            "✓ All 3 words heard right",
            True,
        )

    def test_a_word_by_word_row_says_how_sure_the_model_was(self):
        rows = CheckReport().payload(self._state())["expected"]["rows"]
        assert [row["percent"] for row in rows] == [95, 30, 95]

    def test_every_panel_word_is_in_the_payload_and_a_pair(self):
        labels = CheckReport().payload(self._state())["labels"]
        assert set(PANEL_LABELS) <= set(labels)
        assert {"legend", "expected", "heard"} <= set(labels)
        assert all(text.vi for text in PANEL_LABELS.values())

    def test_a_page_that_shows_the_transcript_leaves_it_out(self):
        assert CheckReport().payload(self._state(), show_heard=False)["heard"] is None

    def test_a_bigger_model_heard_right_is_the_recheck_and_says_so(self):
        stronger = Heard(_transcript(EXPECTED, "medium.en"), None, "medium.en")
        state = self._state(stronger=stronger.against(EXPECTED))
        payload = CheckReport().payload(state)
        assert payload["recheck"] is None
        (card,) = payload["rechecks"]
        assert (card["model"], card["score"], card["ok"]) == (
            "medium.en",
            "✓ All 3 words heard right",
            True,
        )
        assert [row["op"] for row in card["rows"]] == ["match"] * 3
        (verdict,) = payload["verdicts"]
        assert verdict["kind"] == "bigger_hears" and "medium.en" in verdict["line"]

    def test_the_picker_is_the_pages_and_kept_as_given(self):
        picker = {"sources": {"builtin": []}, "labels": {}, "selected": {}}
        recheck = CheckReport().payload(self._state(), recheck=picker)["recheck"]
        assert recheck == picker

    def test_before_the_take_is_heard_only_the_step_shows(self):
        state = CheckState(expected=EXPECTED, busy="open", status="Listening…")
        payload = CheckReport().payload(state)
        assert (payload["heard"], payload["verdicts"], payload["busy"]) == (
            None,
            [],
            "open",
        )

    def test_the_confidence_line_says_what_is_known(self):
        assert CheckReport.confidence_line(_transcript("a")) == (
            "Model confidence 80% · 1.5 s of audio"
        )
        assert CheckReport.confidence_line(DetailedTranscript("a")) == ""


class TestSounds:
    def _state(self, sounds):
        heard = Heard(_transcript("stove"), None, "small.en", sounds)
        return CheckState(
            language="en", expected="serve", take=heard.against("serve", "en")
        )

    def test_the_sounds_section_rows_differences_and_score(self):
        from omnia.core.intelligence.providers.stt.phonemes import (
            PhonemeTranscript,
            TimedPhoneme,
            WordPhonemes,
        )
        from omnia.core.intelligence.speech.pronunciation.check import HeardSounds
        from omnia.core.intelligence.speech.pronunciation.phonemes import (
            SoundComparison,
        )

        transcript = PhonemeTranscript(
            tuple(TimedPhoneme(s) for s in ["s", "t", "oʊ", "v"]),
            (WordPhonemes("serve", ("s", "ˈɜː", "v")),),
            "espeak-ipa",
            model="w2v",
        )
        sounds = HeardSounds(transcript, SoundComparison().compare(transcript), "w2v")

        section = CheckReport().payload(self._state(sounds))["sounds"]

        assert section["heard"] == "s t oʊ v" and "w2v" in section["title"]
        (row,) = section["rows"]
        assert (row["word"], row["expected"], row["heard"], row["known"]) == (
            "serve",
            "s ɜː v",
            "s t oʊ v",
            True,
        )
        assert [d["line"] for d in row["diffs"]] == ["extra /t/", "/ɜː/ heard as /oʊ/"]
        assert (section["score"], section["ok"]) == (
            "✗ 2 of 3 sounds heard right",
            False,
        )

    def test_an_error_has_no_rows(self):
        from omnia.core.intelligence.speech.pronunciation.check import HeardSounds

        section = CheckReport().payload(
            self._state(HeardSounds(error="no sounds model"))
        )
        assert section["sounds"]["error"] == "no sounds model"
        assert section["sounds"]["rows"] == []

    def test_a_one_word_answer_shows_its_sounds_first(self):
        from omnia.core.intelligence.speech.pronunciation.check import HeardSounds

        sounds = HeardSounds(error="x")
        one = CheckReport().payload(self._state(sounds))
        heard = Heard(_transcript("stove"), None, "small.en", sounds)
        several = CheckReport().payload(
            CheckState(
                language="en",
                expected="serve it",
                take=heard.against("serve it", "en"),
            )
        )

        assert one["sounds_first"] is True and several["sounds_first"] is False
        assert CheckReport().payload(self._state(None))["sounds_first"] is False

    def test_words_mode_has_no_sounds_section_and_the_labels_say_sounds(self):
        assert CheckReport().payload(self._state(None))["sounds"] is None
        assert {"sounds_expected", "sounds_heard", "sounds_unknown"} <= set(
            PANEL_LABELS
        )

    def test_realigning_keeps_the_sounds(self):
        from omnia.core.intelligence.speech.pronunciation.check import HeardSounds

        sounds = HeardSounds(error="x")
        assert (
            Heard(_transcript("stove"), None, "m", sounds).against("serve").sounds
            is sounds
        )
