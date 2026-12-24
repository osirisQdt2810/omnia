"""Voice Answer rests while something is read over the card, or the check is open on the back."""

from __future__ import annotations

import types

from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.plugins.reviewing.voice_answer.reviewer.reading import ReadingRest


class _Listener:
    def __init__(self) -> None:
        self.told: list[str] = []

    def rest(self) -> None:
        self.told.append("rest")

    def pause(self) -> None:
        self.told.append("pause")

    def resume(self) -> None:
        self.told.append("resume")


def _rest():
    reading = ReadingPause()
    rest = ReadingRest(reading, lambda: types.SimpleNamespace(id=7))
    question, back, lent = _Listener(), _Listener(), _Listener()
    return reading, rest, question, back, lent


class TestReadingRest:
    def test_all_three_stop_and_go_on(self):
        reading, rest, question, back, lent = _rest()
        rest.start(question=question, back=back, lent=lent)

        reading.hold("panel", 7)
        assert rest.held(types.SimpleNamespace(id=7)) and not rest.held(None)
        reading.release("panel")

        assert question.told == lent.told == ["rest", "resume"]
        assert back.told == ["pause", "resume"]

    def test_closing_the_check_does_not_start_the_back_under_the_panel(self):
        reading, rest, question, back, lent = _rest()
        rest.start(question=question, back=back, lent=lent)

        rest.check_panel(True)
        reading.hold("panel", 7)
        rest.check_panel(False)
        assert "resume" not in back.told

        reading.release("panel")
        assert back.told[-1] == "resume"

    def test_closing_the_panel_does_not_start_the_back_under_the_check(self):
        reading, rest, question, back, lent = _rest()
        rest.start(question=question, back=back, lent=lent)

        reading.hold("panel", 7)
        rest.check_panel(True)
        reading.release("panel")
        assert "resume" not in back.told

        rest.check_panel(False)
        assert back.told[-1] == "resume"

    def test_a_panel_already_open_holds_from_the_start(self):
        reading, rest, question, back, lent = _rest()
        reading.hold("panel", 7)

        rest.start(question=question, back=back, lent=lent)

        assert question.told == ["rest"] and back.told == ["pause"]

    def test_stopped_it_follows_nothing(self):
        reading, rest, question, back, lent = _rest()
        rest.start(question=question, back=back, lent=lent)

        rest.stop()
        reading.hold("panel", 7)
        rest.check_panel(False)

        assert question.told == back.told == lent.told == []
