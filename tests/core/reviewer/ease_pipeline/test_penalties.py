"""The help an answer was given, as one number per showing (ADR-094)."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.ease_pipeline import AnswerPenalties, Showing

ONE = Showing(1, 0)
AGAIN = Showing(1, 1)


class TestAnswerPenalties:
    def test_nothing_declared_is_no_penalty(self):
        assert AnswerPenalties().for_showing(ONE) == 0.0

    def test_a_declaration_is_read_for_its_showing_only(self):
        penalties = AnswerPenalties()
        penalties.declare("stages", ONE, 0.2)

        assert penalties.for_showing(ONE) == 0.2
        assert penalties.for_showing(AGAIN) == 0.0

    def test_a_second_declaration_replaces_the_first(self):
        penalties = AnswerPenalties()
        penalties.declare("stages", ONE, 0.2)
        penalties.declare("stages", ONE, 0.05)

        assert penalties.for_showing(ONE) == 0.05

    @pytest.mark.parametrize("withdraw", ["zero", "call"])
    def test_zero_or_a_withdrawal_drops_it(self, withdraw):
        penalties = AnswerPenalties()
        penalties.declare("stages", ONE, 0.2)

        if withdraw == "zero":
            penalties.declare("stages", ONE, 0.0)
        else:
            penalties.withdraw("stages")
        penalties.withdraw("never-declared")

        assert penalties.for_showing(ONE) == 0.0

    def test_declarers_combine_as_independent_deductions(self):
        penalties = AnswerPenalties()
        penalties.declare("a", ONE, 0.5)
        penalties.declare("b", ONE, 0.5)

        assert penalties.for_showing(ONE) == pytest.approx(0.75)

    @pytest.mark.parametrize(("declared", "read"), [(1.7, 1.0), (-0.3, 0.0)])
    def test_it_is_clamped(self, declared, read):
        penalties = AnswerPenalties()
        penalties.declare("a", ONE, declared)

        assert penalties.for_showing(ONE) == read

    def test_keep_only_drops_every_other_showing(self):
        penalties = AnswerPenalties()
        penalties.declare("a", ONE, 0.2)
        penalties.declare("b", AGAIN, 0.3)

        penalties.keep_only(AGAIN)

        assert penalties.for_showing(ONE) == 0.0
        assert penalties.for_showing(AGAIN) == 0.3

    def test_clear_forgets_everything(self):
        penalties = AnswerPenalties()
        penalties.declare("a", ONE, 0.2)

        penalties.clear()

        assert penalties.for_showing(ONE) == 0.0


class TestShowing:
    def test_a_card_is_read_by_id_and_review_count(self):
        class Card:
            id = 5
            reps = 3

        assert Showing.of(Card()) == Showing(5, 3)

    def test_a_card_without_them_reads_zero(self):
        assert Showing.of(object()) == Showing(0, 0)
