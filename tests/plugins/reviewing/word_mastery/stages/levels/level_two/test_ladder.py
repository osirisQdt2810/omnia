"""How one Level-2 target climbs and falls, answer by answer."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import (
    Ladder,
    Rung,
    TargetState,
    is_right,
)

_START = TargetState()


class TestRight:
    def test_up_one_rung_after_enough_right_in_a_row(self):
        ladder = Ladder(up_after=2)
        once = ladder.after(_START, True)
        assert once == TargetState(Rung.CHOICE, 1)
        assert ladder.after(once, True) == TargetState(Rung.CUE, 0)

    def test_typing_is_the_top(self):
        assert Ladder().after(TargetState(Rung.TYPE, 0), True) == TargetState(
            Rung.TYPE, 1
        )

    def test_back_from_level_one_after_a_right_answer(self):
        assert Ladder().after(TargetState(Rung.LEVEL_ONE), True).rung is Rung.CHOICE


class TestMissed:
    def test_down_one_rung_after_enough_misses_in_a_row(self):
        ladder = Ladder(down_after=2)
        once = ladder.after(TargetState(Rung.TYPE, 3), False)
        assert once == TargetState(Rung.TYPE, -1)
        assert ladder.after(once, False) == TargetState(Rung.CUE, 0)

    def test_a_miss_at_the_choice_goes_back_to_level_one(self):
        assert Ladder().after(_START, False) == TargetState(Rung.LEVEL_ONE, 0)

    def test_or_stays_when_the_template_says_so(self):
        ladder = Ladder(choice_miss_to_level_one=False)
        assert ladder.after(_START, False) == TargetState(Rung.CHOICE, -1)


class TestGrades:
    def test_good_and_easy_are_right_again_and_hard_are_misses(self):
        assert [is_right(e) for e in (1, 2, 3, 4)] == [False, False, True, True]

    def test_each_rung_asks_its_form(self):
        assert Rung.CHOICE.form is AnswerForm.CHOICE
        assert Rung.CUE.form is AnswerForm.CUE and Rung.TYPE.form is AnswerForm.TYPE
