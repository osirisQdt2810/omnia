"""Auto Flip's line on the settings overview (``AutoFlipPlugin.status_summary``)."""

from __future__ import annotations

import pytest

from omnia.core.language import i18n
from omnia.core.language.i18n import tr
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin


def _line(values: dict) -> str:
    return tr(AutoFlipPlugin().status_summary(values))


class TestTheLine:
    def test_it_says_its_timing_and_waiting(self):
        assert _line({}) == "Question 3 s, answer 3 s · waits for audio"
        assert (
            _line(
                {
                    "delay_question_seconds": 2.5,
                    "delay_answer_seconds": 8.0,
                    "wait_for_audio": False,
                }
            )
            == "Question 2.5 s, answer 8 s"
        )

    def test_in_semi_auto_it_says_who_flips(self):
        line = _line({"mode": "semi_auto", "wait_for_audio": False})

        assert line == "You flip; answer 3 s"

    def test_it_reads_vietnamese_in_vietnamese(self):
        i18n.set_language("vi")

        assert _line({}) == "Câu hỏi 3 giây, đáp án 3 giây · chờ audio phát xong"

    @pytest.mark.parametrize(
        "values", [{"delay_answer_seconds": "soon"}, {"delay_answer_seconds": None}]
    )
    def test_a_value_another_build_wrote_wrong_is_refused(self, values):
        # The page then shows the description (gui/shell/settings/page/overview/status_lines).
        with pytest.raises(ValueError):
            AutoFlipPlugin().status_summary(values)
