"""An idea's mark as its page reads it."""

from __future__ import annotations

from omnia.core.reviewer.ease_pipeline import GradeSource, MeasuredEase
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    IdeaMark,
    TeacherNote,
)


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


class TestAFreeAnswer:
    def test_it_carries_its_ticks_and_the_note(self):
        note = TeacherNote.of({"fix": " One  detail. ", "good": None, "other": "x"})
        mark = IdeaMark(0, False, "Yes.", checked=True, ticks=(True, False), note=note)

        payload = mark.payload()

        assert payload["free"] is True and payload["ticks"] == [True, False]
        assert (payload["own"], payload["pending"]) == (False, False)
        assert payload["note"] == {
            "good": "",
            "fix": "One detail.",
            "better": "",
            "error": "",
            "more": (),
        }

    def test_with_nobody_to_write_one_there_is_no_note(self):
        mark = IdeaMark(0, False, "Yes.", checked=True, own=True)

        assert mark.payload()["note"] is None and mark.payload()["ticks"] == []
