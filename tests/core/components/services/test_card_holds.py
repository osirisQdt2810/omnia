"""Card holds: each locking component's mark, and whose a suspended card is."""

from __future__ import annotations

from omnia.core.components.services import CardHolds, HoldMark, lookup

_MEMORY_STAGE = HoldMark("memory_stage", "omwl", "locked")
_PATH = HoldMark("study_path", "omsp", "l")


class TestHoldMark:
    def test_holds_only_on_its_value(self):
        assert _PATH.holds({"omsp": "l"})
        assert not _PATH.holds({"omsp": "u"})
        assert not _PATH.holds({})

    def test_a_foreign_key_holds_nothing(self):
        assert not _MEMORY_STAGE.holds({"omsp": "l", "v": 3})


class TestDeclaring:
    def test_a_declared_mark_is_in_the_snapshot(self):
        CardHolds.declare(_PATH)

        assert CardHolds.now().marks == (_PATH,)
        assert lookup("card_holds.study_path") is _PATH

    def test_withdraw_takes_it_back_and_is_idempotent(self):
        CardHolds.declare(_PATH)

        CardHolds.withdraw("study_path")
        CardHolds.withdraw("study_path")

        assert CardHolds.now().marks == ()

    def test_a_snapshot_does_not_follow_later_changes(self):
        CardHolds.declare(_PATH)
        snapshot = CardHolds.now()

        CardHolds.declare(_MEMORY_STAGE)

        assert snapshot.marks == (_PATH,)
        assert set(CardHolds.now().marks) == {_PATH, _MEMORY_STAGE}

    def test_something_else_under_the_prefix_is_not_a_mark(self):
        from omnia.core.components.services import provide

        provide("card_holds.junk", object())

        assert CardHolds.now().marks == ()


class TestWhoseCard:
    def test_keys_are_every_marks_key(self):
        assert CardHolds([_MEMORY_STAGE, _PATH]).keys == {"omwl", "omsp"}

    def test_two_owners_can_hold_one_card(self):
        holds = CardHolds([_MEMORY_STAGE, _PATH])

        assert holds.holders({"omwl": "locked", "omsp": "l"}) == {
            "memory_stage",
            "study_path",
        }

    def test_held_by_others_ignores_the_asker(self):
        holds = CardHolds([_MEMORY_STAGE, _PATH])

        assert not holds.held_by_others({"omsp": "l"}, "study_path")
        assert holds.held_by_others({"omsp": "l"}, "memory_stage")

    def test_a_released_mark_holds_nothing(self):
        holds = CardHolds([_MEMORY_STAGE, _PATH])

        assert not holds.held_by_others({"omwl": "unlocked"}, "study_path")
        assert holds.holders({"omsp": "u"}) == frozenset()
