"""Grading Status' settings preview: the label on an example card, as the reviewer words it."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.grading.settings.grading_status import GradingStatusSetting


def _preview(**values) -> dict:
    return GradingStatusSetting().settings_preview(values, {})


class TestThePreview:
    def test_it_says_the_grade_and_who_set_it(self):
        answer = _preview()

        assert answer["icon"] == "⚖"
        assert answer["text"] == "→ Good by Typing Accuracy"

    def test_icon_only_keeps_only_the_icon(self):
        assert _preview(compact=True)["text"] == ""

    def test_it_names_where_the_label_sits(self):
        assert _preview(position="top_right")["place"] == "Top right"
        assert _preview()["position"] == "bottom_bar"

    def test_a_place_this_build_does_not_know_is_the_bottom_bar(self):
        answer = _preview(position="the_moon")

        assert (answer["position"], answer["place"]) == (
            "bottom_bar",
            "Bottom bar, after Edit",
        )

    def test_it_reads_vietnamese_in_vietnamese(self):
        i18n.set_language("vi")

        assert _preview(position="top_left")["place"] == "Trên bên trái"
