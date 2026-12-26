"""An idea's mark as its page reads it."""

from __future__ import annotations

from omnia.core.reviewer.ease_pipeline import GradeSource, MeasuredEase
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import IdeaMark


class TestThePayload:
    def test_a_graded_pick(self):
        graded = MeasuredEase(2, 0.754, GradeSource.CHOICE)

        assert IdeaMark(1, True, "TRUE", 0, graded).payload() == {
            "index": 1,
            "right": True,
            "heard": "TRUE",
            "option": 0,
            "ease": 2,
            "grade": "Hard",
            "percent": 75,
            "spoken": False,
        }
        assert IdeaMark(1, True, "TRUE", spoken=True).payload()["spoken"] is True

    def test_nothing_graded_it(self):
        payload = IdeaMark(0, False).payload()

        assert (payload["ease"], payload["grade"], payload["percent"]) == (
            None,
            "",
            None,
        )
        assert payload["option"] is None and payload["heard"] == ""
