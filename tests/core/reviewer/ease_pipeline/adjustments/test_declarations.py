"""The adjustments declared per showing, read per source (ADR-112)."""

from __future__ import annotations

from omnia.core.reviewer.ease_pipeline import (
    AdjustmentDeclarations,
    DifficultyReward,
    GradeSource,
    HelpPenalty,
    Showing,
)

ONE = Showing(1, 0)
AGAIN = Showing(1, 1)
TYPED, CHOICE, SPOKEN = GradeSource.TYPED, GradeSource.CHOICE, GradeSource.SPOKEN
HINT = HelpPenalty(0.05, {TYPED, SPOKEN}, "hint")
LEVEL_TWO = DifficultyReward(0.5, {TYPED, CHOICE, SPOKEN}, "Level 2")


def _values(declared):
    return [(type(a).__name__, a.value) for a in declared]


class TestAdjustmentDeclarations:
    def test_nothing_declared_is_nothing_to_read(self):
        assert AdjustmentDeclarations().for_showing(ONE, TYPED) == []

    def test_a_declaration_is_read_for_its_showing_only(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("stages", ONE, HINT)

        assert _values(declarations.for_showing(ONE, TYPED)) == [("HelpPenalty", 0.05)]
        assert declarations.for_showing(AGAIN, TYPED) == []

    def test_it_is_read_only_by_the_sources_it_applies_to(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("stages", ONE, HINT)
        declarations.declare("stages", ONE, LEVEL_TWO)

        assert _values(declarations.for_showing(ONE, CHOICE)) == [
            ("DifficultyReward", 0.5)
        ]
        assert len(declarations.for_showing(ONE, SPOKEN)) == 2
        assert declarations.for_showing(ONE, GradeSource.BUTTON) == []

    def test_the_owner_is_stamped_on_what_it_declared(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("stages", ONE, HINT)

        assert [a.owner for a in declarations.for_showing(ONE, TYPED)] == ["stages"]

    def test_declaring_the_same_again_counts_it_once(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("stages", ONE, HINT)
        declarations.declare("stages", ONE, HINT)

        assert len(declarations.for_showing(ONE, TYPED)) == 1

    def test_a_declaration_for_another_showing_replaces_the_owners_old_ones(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("stages", ONE, HINT)
        declarations.declare("other", ONE, LEVEL_TWO)

        declarations.declare("stages", AGAIN, HINT)

        assert _values(declarations.for_showing(ONE, TYPED)) == [
            ("DifficultyReward", 0.5)
        ]
        assert len(declarations.for_showing(AGAIN, TYPED)) == 1

    def test_a_zero_adjustment_is_not_kept(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("stages", ONE, HelpPenalty(0.0, {SPOKEN}, "spoken"))

        assert declarations.for_showing(ONE, SPOKEN) == []

    def test_a_withdrawal_drops_every_one_of_the_owners(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("stages", ONE, HINT)
        declarations.declare("stages", ONE, LEVEL_TWO)
        declarations.declare("other", ONE, HelpPenalty(0.1, {TYPED}, "other"))

        declarations.withdraw("stages")
        declarations.withdraw("never-declared")

        assert _values(declarations.for_showing(ONE, TYPED)) == [("HelpPenalty", 0.1)]

    def test_keep_only_drops_every_other_showing(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("a", ONE, HINT)
        declarations.declare("b", AGAIN, LEVEL_TWO)

        declarations.keep_only(AGAIN)

        assert declarations.for_showing(ONE, TYPED) == []
        assert len(declarations.for_showing(AGAIN, TYPED)) == 1

    def test_clear_forgets_everything(self):
        declarations = AdjustmentDeclarations()
        declarations.declare("a", ONE, HINT)

        declarations.clear()

        assert declarations.for_showing(ONE, TYPED) == []
