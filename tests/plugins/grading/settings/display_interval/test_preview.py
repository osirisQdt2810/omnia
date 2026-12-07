"""Display Interval's settings preview: an answer bar in the reviewer's own words."""

from __future__ import annotations

from omnia.plugins.grading.settings.display_interval import DisplayIntervalSetting
from omnia.plugins.grading.settings.display_interval.formatting.interval_text import (
    interval_label,
)


class TestThePreview:
    def test_its_label_is_the_reviewers(self):
        answer = DisplayIntervalSetting().settings_preview({}, {})

        assert answer["label"] == interval_label(12 * 86_400) == "interval: 12d"

    def test_it_shows_the_four_buttons_with_their_intervals(self):
        answer = DisplayIntervalSetting().settings_preview({}, {})

        assert [(b["name"], b["interval"]) for b in answer["buttons"]] == [
            ("Again", "10m"),
            ("Hard", "4d"),
            ("Good", "12d"),
            ("Easy", "21d"),
        ]
