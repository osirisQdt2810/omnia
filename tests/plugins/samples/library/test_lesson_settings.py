"""Idea by Idea's settings on every lesson card that has an opening: played, or not, and the grade."""

from __future__ import annotations

import pytest

from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.interview_lesson import CALL
from tests.plugins.samples.library.listening_lesson import LESSON, clips
from tests.plugins.samples.library.quiz_lesson import ROUND
from tests.plugins.samples.library.speaking_lesson import THEME, TOPIC
from tests.plugins.samples.library.writing_lesson import ESSAY, REPORT

#: A Listening lesson whose narrator says the situation and the task first.
_NARRATED = {
    **LESSON,
    "Audio": clips("situation.mp3", "task.mp3", *(f"w{n}.mp3" for n in range(7))),
    "Echo audio": clips("write.mp3", "e0.mp3", "e1.mp3"),
}
_CARDS = {
    ("ielts-listening", "Fill in"): _NARRATED,
    ("ielts-listening", "Dictation"): _NARRATED,
    ("ielts-speaking", "Ask 1"): TOPIC,
    ("ielts-speaking", "Talk 2"): THEME,
    ("ielts-writing", "Plan 1"): REPORT,
    ("ielts-writing", "Draft 2"): ESSAY,
    ("learning-quiz", "Lesson"): ROUND,
    ("interview-speaking", "Question 1"): CALL,
    ("interview-speaking", "Full conversation"): CALL,
}
_BEGIN = """omnia({begin: function () {
  return {ok: true, voice: false, auto: false, teacher: true, opening: %s, tuning: {}, marks: []}; }});
window.omniaCard.reps = 4;"""
_WHAT = (
    "out.push(clips()); hear(); pass(3000); hear(); out.push(clips().length);"
    "out.push(!!document.querySelector('.lc-opening'));"
)


def _side(sample: str, card: str) -> str:
    return IeltsSample(sample).side(card, False, _CARDS[(sample, card)])


@pytest.mark.parametrize(("sample", "card"), list(_CARDS), ids=lambda part: part)
class TestTheOpening:
    def test_not_played_by_itself_the_first_idea_comes_after_a_moment(
        self, sample, card
    ):
        side = _side(sample, card)
        _, played, _open = run_page(LESSON_PAGE, _BEGIN % "true", side, _WHAT)

        early, alone, still_open = run_page(LESSON_PAGE, _BEGIN % "false", side, _WHAT)

        assert early == [], "nothing sounds by itself while the words can be read"
        assert alone < played, "the opening's own clips are left out"
        assert still_open is False, "the first idea is asked"

    def test_its_play_button_plays_it_all_the_same(self, sample, card):
        side = _side(sample, card)
        hear = "hear(); out.push(clips()[0]);"
        (first,) = run_page(LESSON_PAGE, _BEGIN % "true", side, hear)

        (asked,) = run_page(
            LESSON_PAGE,
            _BEGIN % "false",
            side,
            "pass(500); window.omniaReplay(); " + hear,
        )

        assert asked == first
