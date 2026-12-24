"""A Speaking test heard answer by answer through Voice Answer's practice (a fake one)."""

from __future__ import annotations

import pytest

from omnia.core.components import services
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.spoken import SpokenTest


class Practice:
    """Voice Answer's spoken practice: each hold is answered when the test says so."""

    def __init__(self) -> None:
        self.reports: list = []
        self.released: list[int] = []
        self.cancels = 0
        self.fails: Exception | None = None

    def hold(self, report):
        if self.fails:
            raise self.fails
        turn = len(self.reports)
        self.reports.append(report)
        return lambda: self.released.append(turn)

    def say(self, turn: int, text: str = "", error: str = "") -> None:
        self.reports[turn]({"text": text, "error": error, "done": True})

    def cancel(self) -> None:
        self.cancels += 1


@pytest.fixture
def practice():
    fake = Practice()
    services.provide(SpokenTest.VOICE, fake)
    yield fake
    services.revoke(SpokenTest.VOICE)


@pytest.fixture
def changes() -> list[int]:
    return []


@pytest.fixture
def test(practice, changes) -> SpokenTest:
    spoken = SpokenTest(lambda: changes.append(1))
    spoken.begin(5)
    return spoken


class TestHearingATest:
    def test_a_transcript_goes_to_its_own_question_whenever_it_arrives(
        self, test, practice, changes
    ):
        assert test.start(0, 1, "Q0?")
        assert test.start(1, 1, "Q1?")
        assert practice.released == [0]
        practice.say(1, "second")
        assert test.pending == 1
        practice.say(0, " first \n answer ")
        assert [turn.text for turn in test.turns()] == ["first answer", "second"]
        assert test.pending == 0 and len(changes) == 2

    def test_an_update_before_the_end_is_not_the_answer(self, test, practice):
        test.start(0, 1, "Q0?")
        practice.reports[0]({"text": "half", "done": False})
        assert test.pending == 1 and test.turns()[0].text == ""

    def test_stopping_twice_releases_once(self, test, practice):
        test.start(0, 1, "Q0?")
        test.stop()
        test.stop()
        assert practice.released == [0]


class TestWhatGoesWrong:
    def test_the_first_error_is_kept_and_the_test_goes_on(self, test, practice):
        test.start(0, 1, "Q0?")
        practice.say(0, error="no microphone")
        test.start(1, 1, "Q1?")
        practice.say(1, error="another")
        assert test.error == "no microphone"
        assert [turn.text for turn in test.turns()] == ["", ""]

    def test_a_practice_that_raises_is_an_error_not_a_crash(self, test, practice):
        practice.fails = RuntimeError("busy")
        assert test.start(0, 1, "Q0?") is False
        assert test.error == "busy" and test.pending == 0

    def test_without_voice_answer_nothing_is_heard(self):
        test = SpokenTest()
        test.begin(5)
        assert not test.available() and test.start(0, 1, "Q?") is False
        assert test.turns() == ()


class TestANewSitting:
    def test_the_last_ones_late_words_are_dropped(self, test, practice, changes):
        test.start(0, 1, "Q0?")
        test.begin(6)
        assert practice.cancels == 1
        practice.say(0, "late")
        assert test.turns() == () and changes == []
        assert test.is_for(6) and not test.is_for(5)

    def test_nothing_in_progress_leaves_the_microphone_alone(self, test, practice):
        test.cancel()
        assert practice.cancels == 0
