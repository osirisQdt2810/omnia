"""Anki's scheduler for one simulated card: steps, lapses and intervals (journey.scheduler).

On FSRS-6's defaults with Anki's default steps (learning 1m 10m, relearning 10m).
"""

from __future__ import annotations

import pytest

from omnia.gui.reviewing.word_mastery.journey.fsrs import (
    FsrsModel,
    Grade,
    MemoryState,
    Scheduling,
)
from omnia.gui.reviewing.word_mastery.journey.scheduler import (
    DAY,
    CardScheduler,
    SimulatedCard,
)
from omnia.plugins.reviewing.word_mastery.stages.memory import CardState

_DEFAULT = CardScheduler(Scheduling())


def _waits(card: SimulatedCard, scheduler: CardScheduler = _DEFAULT):
    return {g: o.wait for g, o in scheduler.outcomes(card).items()}


def _after(*grades: Grade, scheduler: CardScheduler = _DEFAULT) -> SimulatedCard:
    card = SimulatedCard()
    for grade in grades:
        card = scheduler.outcomes(card)[grade]
    return card


class TestANewCard:
    def test_its_answers_wait_as_anki_s_buttons_say(self):
        # Again: the first step; Hard: between the first two; Good: the second; Easy: 8 days.
        assert _waits(SimulatedCard()) == {
            Grade.AGAIN: 1.0,
            Grade.HARD: 5.5,
            Grade.GOOD: 10.0,
            Grade.EASY: 8 * DAY,
        }

    def test_its_first_answer_sets_its_memory_from_the_grade(self):
        for grade in Grade:
            card = _after(grade)
            assert card.memory == FsrsModel(Scheduling()).first(grade)

    def test_a_step_keeps_it_learning_and_easy_graduates_it(self):
        assert _after(Grade.GOOD).state is CardState.LEARNING
        assert _after(Grade.GOOD).step == 1
        assert _after(Grade.EASY).state is CardState.REVIEW

    def test_with_no_learning_steps_a_sub_day_interval_keeps_it_learning(self):
        # Again: S 0.212, an interval of 0.212 days (305 minutes), under half a day, so Anki
        # keeps it learning that long; Hard S 1.29 → 1 day, Good 2, Easy 8 graduate it.
        scheduler = CardScheduler(Scheduling(learning_steps=()))

        outcomes = scheduler.outcomes(SimulatedCard())

        again = outcomes[Grade.AGAIN]
        assert again.state is CardState.LEARNING
        assert again.wait == pytest.approx(0.212 * DAY) and again.day == 0
        assert [outcomes[g].state for g in (Grade.HARD, Grade.GOOD, Grade.EASY)] == [
            CardState.REVIEW
        ] * 3
        assert [
            outcomes[g].wait / DAY for g in (Grade.HARD, Grade.GOOD, Grade.EASY)
        ] == [
            1,
            2,
            8,
        ]

    def test_with_no_learning_steps_and_no_short_term_every_answer_graduates_it(self):
        scheduler = CardScheduler(Scheduling(learning_steps=(), short_term=False))

        outcomes = scheduler.outcomes(SimulatedCard())

        assert all(o.state is CardState.REVIEW for o in outcomes.values())
        assert outcomes[Grade.AGAIN].wait == DAY

    def test_hard_on_the_only_step_waits_half_as_long_again(self):
        scheduler = CardScheduler(Scheduling(learning_steps=(10.0,)))

        assert _waits(SimulatedCard(), scheduler)[Grade.HARD] == 15.0


class TestALearningCard:
    def test_good_on_the_last_step_graduates_it_easy_a_day_or_more_past(self):
        on_last = _after(Grade.GOOD)

        waits = _waits(on_last)

        # Again: back to the first step; Hard: this step again; Good: S 2.31 → 2 days.
        assert waits[Grade.AGAIN] == 1.0 and waits[Grade.HARD] == 10.0
        assert waits[Grade.GOOD] == 2 * DAY and waits[Grade.EASY] == 4 * DAY

    def test_its_steps_are_the_same_day_so_its_memory_takes_short_term_steps(self):
        on_last = _after(Grade.GOOD)

        again = _DEFAULT.outcomes(on_last)[Grade.AGAIN]

        assert on_last.elapsed_days == 0
        assert again.memory is not None and again.memory.stability == pytest.approx(
            0.7751, abs=1e-3
        )


class TestAReviewCard:
    def test_again_is_a_lapse_into_relearning(self):
        due = _after(Grade.GOOD, Grade.GOOD)

        lapsed = _DEFAULT.outcomes(due)[Grade.AGAIN]

        assert (due.day, due.elapsed_days) == (2, 2)
        assert lapsed.state is CardState.RELEARNING and lapsed.wait == 10.0
        assert lapsed.memory is not None and lapsed.memory.stability < 1.0

    def test_relearned_it_graduates_again_at_its_lowered_memory(self):
        relearning = _after(Grade.GOOD, Grade.GOOD, Grade.AGAIN)

        back = _DEFAULT.outcomes(relearning)[Grade.GOOD]

        assert back.state is CardState.REVIEW and back.wait == DAY

    def test_with_no_relearning_steps_a_lapse_waits_its_interval(self):
        scheduler = CardScheduler(Scheduling(relearning_steps=()))
        due = _after(Grade.GOOD, Grade.GOOD, scheduler=scheduler)

        lapsed = scheduler.outcomes(due)[Grade.AGAIN]

        assert lapsed.state is CardState.REVIEW and lapsed.wait == DAY

    def test_with_no_relearning_steps_a_sub_day_lapse_keeps_it_relearning(self):
        # S 1, D 10, a day on (R 0.9): 1.4835 * 10^-0.0614 * (2^0.2629 - 1) * e^(1.6483 * 0.1)
        #   = 0.303 days, under half a day: Anki relearns it for that long.
        scheduler = CardScheduler(Scheduling(relearning_steps=()))
        due = SimulatedCard(
            state=CardState.REVIEW, memory=MemoryState(1.0, 10.0), due=DAY
        )

        lapsed = scheduler.outcomes(due)[Grade.AGAIN]

        assert lapsed.state is CardState.RELEARNING
        assert lapsed.wait == pytest.approx(0.303 * DAY, abs=1.0)

    def test_its_passing_intervals_grow_with_the_grade(self):
        # S 2.31 two days on: Hard 8, Good 11, Easy 19 days.
        waits = _waits(_after(Grade.GOOD, Grade.GOOD))

        assert [waits[g] / DAY for g in (Grade.HARD, Grade.GOOD, Grade.EASY)] == [
            8,
            11,
            19,
        ]

    def test_good_waits_a_day_past_hard_and_easy_a_day_past_good(self):
        # A day after a 1000-day memory of the hardest card, recall has barely fallen: each
        # grade's own interval is the same, so Anki spreads them a day apart.
        card = SimulatedCard(
            state=CardState.REVIEW, memory=MemoryState(1000.0, 10.0), due=DAY
        )

        waits = _waits(card)

        assert waits[Grade.GOOD] == waits[Grade.HARD] + DAY
        assert waits[Grade.EASY] == waits[Grade.GOOD] + DAY

    def test_no_interval_passes_the_maximum(self):
        scheduler = CardScheduler(Scheduling(maximum_interval=5))
        card = SimulatedCard(
            state=CardState.REVIEW, memory=MemoryState(100.0, 5.0), due=DAY
        )

        waits = _waits(card, scheduler)

        assert [waits[g] for g in (Grade.HARD, Grade.GOOD, Grade.EASY)] == [5 * DAY] * 3

    def test_an_interval_starts_from_the_day_it_was_answered_on(self):
        on_last = _after(Grade.GOOD)  # 10 minutes in

        graduated = _DEFAULT.outcomes(on_last)[Grade.GOOD]

        assert (graduated.due, graduated.answered) == (2 * DAY, 10.0)
