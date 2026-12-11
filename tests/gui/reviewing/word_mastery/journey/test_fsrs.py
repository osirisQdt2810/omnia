"""FSRS for all four grades: a card's stability, difficulty, recall and interval (journey.fsrs).

The expected numbers are FSRS-6's published formulas worked by hand on its default parameters
(the arithmetic is written beside the less obvious ones); the same numbers come out of the
reference ``fsrs`` package (py-fsrs 6.3) for these inputs, except a same-day Hard, where this
follows fsrs-rs (Anki's) and lets Hard lower stability.
"""

from __future__ import annotations

import math

import pytest

from omnia.gui.reviewing.word_mastery.journey.fsrs import (
    DEFAULT_WEIGHTS,
    FsrsModel,
    Grade,
    MemoryState,
    Scheduling,
)

_DEFAULT = FsrsModel(Scheduling())
_A_CARD = MemoryState(10.0, 5.0)


class TestTheFirstAnswer:
    @pytest.mark.parametrize(
        ("grade", "stability", "difficulty"),
        [
            # S = w[G-1]; D = w4 - e^(w5*(G-1)) + 1, within 1..10.
            (Grade.AGAIN, 0.212, 6.4133),
            (Grade.HARD, 1.2931, 5.1122),
            (Grade.GOOD, 2.3065, 2.1181),
            (Grade.EASY, 8.2956, 1.0),  # 6.4133 - e^2.5002 + 1 = -4.77, held at 1
        ],
    )
    def test_each_grade_starts_its_own_memory(self, grade, stability, difficulty):
        state = _DEFAULT.first(grade)

        assert state.stability == pytest.approx(stability)
        assert state.difficulty == pytest.approx(difficulty, abs=1e-3)


class TestAReview:
    @pytest.mark.parametrize(
        ("grade", "stability", "difficulty"),
        [
            # Lapse: 1.4835 * 5^-0.0614 * (11^0.2629 - 1) * e^(1.6483 * 0.1) = 1.392,
            # under 10 / e^(0.5425 * 0.0912). D: 5 + 5 * 6.0388 / 9 = 8.355, reverted by w7.
            (Grade.AGAIN, 1.3920, 8.3418),
            # Recall: e^1.8722 * 6 * 10^-0.1666 * (e^0.0796 - 1) = 2.2027, times w15 for Hard.
            (Grade.HARD, 23.2469, 6.6660),
            (Grade.GOOD, 32.0267, 4.9902),
            (Grade.EASY, 51.2539, 3.3145),  # times w16
        ],
    )
    def test_each_grade_at_90_percent_recall(self, grade, stability, difficulty):
        state = _DEFAULT.review(_A_CARD, 0.9, grade)

        assert state.stability == pytest.approx(stability, abs=1e-3)
        assert state.difficulty == pytest.approx(difficulty, abs=1e-3)

    def test_a_lapse_never_leaves_more_than_a_same_day_again(self):
        # Long-term, 0.735 days; a short memory's cap, 0.5 / e^(w17 * w18), is lower.
        state = _DEFAULT.review(MemoryState(0.5, 1.0), 0.1, Grade.AGAIN)

        assert state.stability == pytest.approx(0.5 / math.exp(0.5425 * 0.0912))

    def test_each_review_lengthens_memory_and_more_the_lower_recall_was(self):
        on_time = _DEFAULT.review(_A_CARD, 0.9, Grade.GOOD)
        late = _DEFAULT.review(_A_CARD, 0.7, Grade.GOOD)

        assert on_time.stability > _A_CARD.stability
        assert late.stability > on_time.stability


class TestALearningStep:
    @pytest.mark.parametrize(
        ("grade", "stability"),
        [
            # S * e^(w17 * (G - 3 + w18)) * S^-w19, never lower for Good or Easy (fsrs-rs).
            (Grade.AGAIN, 0.7751),
            # Hard may lower it: 2.3065 * e^(0.5425 * -0.9088) * 2.3065^-0.0658
            #   = 2.3065 * 0.61078 * 0.94650 = 1.3334.
            (Grade.HARD, 1.3334),
            (Grade.GOOD, 2.3065),
            (Grade.EASY, 3.9461),
        ],
    )
    def test_each_grade_the_same_day(self, grade, stability):
        state = _DEFAULT.same_day(_DEFAULT.first(Grade.GOOD), grade)

        assert state.stability == pytest.approx(stability, abs=1e-3)


class TestAGoodStreak:
    def test_the_documented_walk_from_new_to_type(self):
        # Review 3 two days in (S 2.3), review 4 at day 13 (S 11): the numbers the guide uses.
        state = _DEFAULT.first(Grade.GOOD)
        interval = _DEFAULT.interval(state.stability)
        state = _DEFAULT.review(
            state, _DEFAULT.retrievability(state.stability, interval), Grade.GOOD
        )

        assert interval == 2
        assert state.stability == pytest.approx(10.96, abs=0.05)
        assert _DEFAULT.interval(state.stability) == 11


class TestTheInterval:
    def test_recall_falls_to_the_desired_retention_by_then(self):
        assert _DEFAULT.retrievability(30.0, 30.0) == pytest.approx(0.9)
        assert _DEFAULT.interval(30.0) == 30

    def test_a_lower_retention_waits_longer(self):
        lower = FsrsModel(Scheduling(desired_retention=0.8))

        assert lower.interval(30.0) > 30

    def test_it_is_a_day_at_least_and_the_maximum_at_most(self):
        capped = FsrsModel(Scheduling(maximum_interval=50))

        assert _DEFAULT.interval(0.2) == 1
        assert capped.interval(400.0) == 50


class TestReadingAPreset:
    def test_fsrs_6_parameters_are_used_as_they_are(self):
        params = [round(w * 1.1, 4) for w in DEFAULT_WEIGHTS]

        read = Scheduling.of(
            params=params,
            desired_retention=0.85,
            maximum_interval=365,
            learning_steps=[15],
            relearning_steps=[5, 30],
        )

        assert read.weights == tuple(params) and read.decay == params[20]
        assert (read.desired_retention, read.maximum_interval) == (0.85, 365)
        assert (read.learning_steps, read.relearning_steps) == ((15.0,), (5.0, 30.0))

    @pytest.mark.parametrize("count", [17, 19])
    def test_an_older_set_is_read_with_its_own_curve(self, count):
        read = Scheduling.of(
            params=DEFAULT_WEIGHTS[:count],
            desired_retention=0.9,
            maximum_interval=36500,
            learning_steps=[1, 10],
            relearning_steps=[10],
        )

        assert len(read.weights) == 21 and read.decay == 0.5
        # No short-term power: a learning step keeps stability as it was.
        state = FsrsModel(read).first(Grade.GOOD)
        assert FsrsModel(read).same_day(state, Grade.GOOD).stability >= state.stability

    @pytest.mark.parametrize(
        ("params", "short_term"),
        [
            (DEFAULT_WEIGHTS, True),
            (DEFAULT_WEIGHTS[:19], True),
            (DEFAULT_WEIGHTS[:17], False),
            ((), False),  # an unoptimised preset holds none: Anki allows no short term
            ((*DEFAULT_WEIGHTS[:17], 0.0, 0.5, 0.1), False),
        ],
    )
    def test_short_term_waits_need_the_preset_s_own_w17_and_w18(
        self, params, short_term
    ):
        read = Scheduling.of(
            params=params,
            desired_retention=0.9,
            maximum_interval=36500,
            learning_steps=[],
            relearning_steps=[],
        )

        assert read.short_term is short_term

    def test_a_fsrs_4_5_set_has_its_difficulty_start_converted(self):
        legacy = list(DEFAULT_WEIGHTS[:17])
        legacy[4], legacy[5], legacy[6] = 4.93, 0.94, 2.0

        read = Scheduling.of(
            params=legacy,
            desired_retention=0.9,
            maximum_interval=36500,
            learning_steps=[1, 10],
            relearning_steps=[10],
        )

        # Unconverted, 4.93 - e^(2 * 0.94) + 1 is below the floor and reads as 1.
        assert FsrsModel(read).first(Grade.GOOD).difficulty == pytest.approx(
            5.366, abs=1e-3
        )
        assert read.weights[6] == pytest.approx(2.5)
        assert read.weights[:4] == tuple(legacy[:4])

    def test_what_cannot_be_read_is_the_default(self):
        read = Scheduling.of(
            params=[1.0, 2.0],
            desired_retention=0,
            maximum_interval=0,
            learning_steps=[-1, 0],
            relearning_steps=[],
        )

        assert read.weights == DEFAULT_WEIGHTS
        assert (read.desired_retention, read.maximum_interval) == (0.9, 36500)
        assert (read.learning_steps, read.relearning_steps) == ((), ())
