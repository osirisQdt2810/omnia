"""Which forms a card template allows, and the order a showing tries them in (ADR-110)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, FormTicks

CHOICE, CUE, TYPE = AnswerForm.CHOICE, AnswerForm.CUE, AnswerForm.TYPE


class TestReading:
    def test_absent_or_unreadable_ticks_are_on(self):
        assert FormTicks.of(None) == FormTicks()
        assert FormTicks.of({"choice": "no", "cue": 1}) == FormTicks()
        assert FormTicks.of({"type": False}) == FormTicks(type=False)

    def test_stored_round_trips(self):
        ticks = FormTicks(choice=False)
        assert FormTicks.of(ticks.stored()) == ticks
        assert ticks.stored() == {"choice": False, "cue": True, "type": True}


class TestTheOrder:
    @pytest.mark.parametrize(
        ("ticks", "wanted", "order"),
        [
            (FormTicks(), CHOICE, (CHOICE, CUE, TYPE)),
            (FormTicks(), CUE, (CUE, TYPE, CHOICE)),
            (FormTicks(), TYPE, (TYPE, CUE, CHOICE)),
            # A new card with the choice unticked: the next harder form, a cue.
            (FormTicks(choice=False), CHOICE, (CUE, TYPE)),
            # The cue unticked mid-way: typing first, the choice after.
            (FormTicks(cue=False), CUE, (TYPE, CHOICE)),
            # Only typing ticked: always typed.
            (FormTicks(choice=False, cue=False), CHOICE, (TYPE,)),
            # Only the choice ticked, on a strong card: the nearest easier form.
            (FormTicks(cue=False, type=False), TYPE, (CHOICE,)),
            (FormTicks(type=False), TYPE, (CUE, CHOICE)),
        ],
    )
    def test_the_next_harder_then_the_nearest_easier(self, ticks, wanted, order):
        assert ticks.order(wanted) == order

    def test_none_ticked_asks_nothing(self):
        none = FormTicks(False, False, False)
        assert none.none and none.order(CUE) == ()
        assert not FormTicks().none
