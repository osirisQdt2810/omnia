"""Each target's ladder in a few bytes of the card's custom data."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import (
    LADDER_KEY,
    LadderRecord,
    Rung,
    TargetState,
)


class TestTheRecord:
    def test_round_trip(self):
        states = {
            "a": TargetState(Rung.CUE, 0),
            "b": TargetState(Rung.CHOICE, 1),
            "c": TargetState(Rung.LEVEL_ONE, -2),
        }
        value = LadderRecord.encode(states)
        assert value == "a2jb1kc0h"
        assert LadderRecord.read({LADDER_KEY: value}) == states

    def test_five_targets_fit_with_room_to_spare(self):
        states = {k: TargetState(Rung.TYPE, 9) for k in "abcde"}
        assert len(LadderRecord.encode(states)) == 15

    def test_a_streak_past_nine_is_kept_at_nine(self):
        value = LadderRecord.encode({"a": TargetState(Rung.CUE, 40)})
        assert LadderRecord.read({LADDER_KEY: value})["a"].streak == 9

    def test_unreadable_is_no_ladder(self):
        assert LadderRecord.read({}) == {}
        assert LadderRecord.read({LADDER_KEY: 12}) == {}
        assert LadderRecord.read({LADDER_KEY: "zz?"}) == {}

    def test_one_state_replaced_the_others_kept(self):
        stored = {LADDER_KEY: "a2jb1k", "omwl": "x"}
        value = LadderRecord.with_state(stored, "a", TargetState(Rung.TYPE, 0))
        assert value == "a3jb1k"
