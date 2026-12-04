"""Tests for each feature's status line on the overview."""

from __future__ import annotations

import pytest

from omnia.core import i18n
from omnia.core.i18n import tr
from omnia.gui.settings.page import StatusLines


def _line(plugin_id: str, values: dict, **kw) -> str:
    return tr(StatusLines(**kw).of(plugin_id, values))


class TestEachLine:
    def test_auto_flip_says_its_timing_and_waiting(self):
        assert _line("auto_flip", {}) == "Question 3 s, answer 3 s · waits for audio"
        assert (
            _line(
                "auto_flip",
                {
                    "delay_question_seconds": 2.5,
                    "delay_answer_seconds": 8.0,
                    "wait_for_audio": False,
                },
            )
            == "Question 2.5 s, answer 8 s"
        )

    def test_auto_flip_in_semi_auto_says_who_flips(self):
        line = _line("auto_flip", {"mode": "semi_auto", "wait_for_audio": False})

        assert line == "You flip; answer 3 s"

    def test_audio_speed_says_both_rates(self):
        assert _line("audio_speed", {"rate": 1.25}) == "Front 1.25×, back 1×"

    def test_voice_answer_says_its_keys_as_this_platform_writes_them(self):
        line = _line(
            "voice_answer",
            {"shortcut": "Ctrl+Shift+R", "grade_from_coverage": True},
            describe_shortcut=lambda keys: "⇧⌘R",
        )

        assert line == "Record with ⇧⌘R · grades from what you said"
        assert _line("voice_answer", {"shortcut": ""}) == "No record shortcut"

    def test_typing_accuracy_says_its_marks(self):
        assert _line("typed_accuracy", {}) == "Pass mark 70%"
        assert (
            _line(
                "typed_accuracy",
                {"threshold": 0.8, "again_threshold": 0.4, "high_threshold": 0.95},
            )
            == "Again below 40% · Pass mark 80% · Easy from 95%"
        )

    def test_a_band_switched_off_is_not_said(self):
        line = _line(
            "typed_accuracy",
            {
                "again_threshold": 0.4,
                "again_ease": "no",
                "high_threshold": 0.95,
                "high_ease": "no",
            },
        )

        assert line == "Pass mark 70%"

    def test_overdue_guard_says_when_it_caps_and_when_it_escalates(self):
        assert (
            _line("overdue_guard", {})
            == "Caps to Hard from 0.8× the interval late · Again when Hard would wait over 7 days"
        )
        assert (
            _line("overdue_guard", {"force_again_after_days": 0})
            == "Caps to Hard from 0.8× the interval late"
        )

    def test_phrase_check_says_its_languages_and_deck(self):
        line = _line(
            "phrase_check",
            {
                "target_language": "English",
                "language": "Vietnamese",
                "save_deck": "Fixes",
            },
        )

        assert line == "Corrects into English, explains in Vietnamese · saves to Fixes"


class TestWhenThereIsNoLine:
    def test_a_feature_without_one_shows_its_description(self):
        assert StatusLines().of("smart_notes", {}) == ""

    @pytest.mark.parametrize(
        "values",
        [{"delay_answer_seconds": "soon"}, {"delay_answer_seconds": None}],
    )
    def test_a_value_another_build_wrote_wrong_leaves_it_out(self, values):
        assert StatusLines().of("auto_flip", values) == ""


class TestTheLanguage:
    def test_every_line_reads_vietnamese_in_vietnamese(self):
        i18n.set_language("vi")

        assert (
            _line("auto_flip", {})
            == "Câu hỏi 3 giây, đáp án 3 giây · chờ audio phát xong"
        )
        assert _line("typed_accuracy", {}) == "Ngưỡng đạt 70%"
