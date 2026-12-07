"""Typing Accuracy's line on the settings overview (``status_summary``)."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.language.i18n import tr
from omnia.plugins.grading.typed_accuracy import TypedAccuracyPlugin


def _line(values: dict) -> str:
    return tr(TypedAccuracyPlugin().status_summary(values))


class TestTheLine:
    def test_it_says_its_marks(self):
        assert _line({}) == "Pass mark 70%"
        assert (
            _line({"threshold": 0.8, "again_threshold": 0.4, "high_threshold": 0.95})
            == "Again below 40% · Pass mark 80% · Easy from 95%"
        )

    def test_a_band_switched_off_is_not_said(self):
        line = _line(
            {
                "again_threshold": 0.4,
                "again_ease": "no",
                "high_threshold": 0.95,
                "high_ease": "no",
            }
        )

        assert line == "Pass mark 70%"

    def test_it_reads_vietnamese_in_vietnamese(self):
        i18n.set_language("vi")

        assert _line({}) == "Ngưỡng đạt 70%"
