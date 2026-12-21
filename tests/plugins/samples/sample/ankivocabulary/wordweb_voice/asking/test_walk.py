"""One showing's walk through the blanks: right, wrong, skipped, the mean score, an early flip,
and a turn that could not listen."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.spoken_answer import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    SpokenOutcome,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking import (
    FAMILY,
    OPPOSITE,
    SYNONYM,
    Blank,
    BlankWalk,
)

SYN = Blank(SYNONYM, "sturdy")
ANT = Blank(OPPOSITE, "fragile")
FAM = Blank(FAMILY, "robustness")


def _walk(*blanks: Blank) -> BlankWalk:
    walk = BlankWalk(7, 3)
    walk.start(blanks or (SYN, ANT, FAM))
    return walk


def _said(score: float, verdict: str = CORRECT, heard: str = "x") -> SpokenOutcome:
    return SpokenOutcome(heard, score, verdict)


class TestTheOrder:
    def test_each_blank_in_turn_a_wrong_one_moving_on_at_once(self):
        walk = _walk()

        assert walk.next_blank() == SYN
        walk.record(SYN, _said(1.0))
        assert walk.next_blank() == ANT
        walk.record(ANT, _said(0.0, INCORRECT))
        # Wrong: straight on to the next one.
        assert walk.next_blank() == FAM
        walk.record(FAM, _said(0.9))
        assert walk.next_blank() is None and walk.finished

    def test_a_missing_blank_is_skipped(self):
        walk = _walk(SYN, FAM)

        walk.record(SYN, _said(1.0))

        assert walk.next_blank() == FAM

    def test_it_starts_once(self):
        walk = _walk()

        assert walk.start((SYN,)) is False
        assert walk.blanks == (SYN, ANT, FAM)


class TestTheScore:
    def test_the_card_scores_the_mean_of_its_blanks(self):
        walk = _walk()
        walk.record(SYN, _said(1.0))
        walk.record(ANT, _said(0.0, INCORRECT))
        walk.record(FAM, _said(0.9))

        assert walk.mean() == pytest.approx(0.6333, abs=1e-3)
        assert walk.line() == "≈ 100% · ≠ 0% · ⟲ 90%"

    def test_two_blanks_score_the_mean_of_two(self):
        walk = _walk(SYN, ANT)
        walk.record(SYN, _said(1.0))
        walk.record(ANT, _said(0.5))

        assert walk.mean() == pytest.approx(0.75)

    def test_no_mean_before_every_blank_is_in(self):
        walk = _walk()
        walk.record(SYN, _said(1.0))

        assert (walk.finished, walk.mean(), walk.line()) == (False, None, "≈ 100%")

    def test_a_walk_with_no_blanks_grades_nothing(self):
        walk = BlankWalk(7, 3)
        walk.start(())

        assert (walk.finished, walk.mean()) == (False, None)


class TestTurnedOverEarly:
    def test_a_blank_not_said_counts_zero(self):
        walk = _walk()
        walk.record(SYN, _said(1.0))

        walk.close()

        assert walk.finished and walk.mean() == pytest.approx(1 / 3)
        assert walk.outcome_of(ANT).verdict == NO_ANSWER
        assert walk.next_blank() is None
        # Late outcomes are not kept.
        assert walk.record(ANT, _said(1.0)) is False


class TestAFailedTurn:
    def test_it_stops_the_walk_and_grades_nothing(self):
        walk = _walk()
        walk.record(SYN, _said(1.0))

        walk.record(ANT, SpokenOutcome.failed("no microphone"))
        walk.close()

        assert walk.error == "no microphone"
        assert (walk.next_blank(), walk.finished, walk.mean()) == (None, False, None)
