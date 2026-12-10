"""FSRS for Good answers: a card's stability, recall and next interval (journey.fsrs)."""

from __future__ import annotations

import pytest

from omnia.gui.reviewing.word_mastery.journey.fsrs import (
    DEFAULT_WEIGHTS,
    FsrsModel,
    MemoryState,
    Scheduling,
)

_DEFAULT = FsrsModel(Scheduling())


class TestAGoodStreak:
    def test_the_first_good_is_fsrs_defaults_start(self):
        state = _DEFAULT.first()

        assert state.stability == pytest.approx(2.3065)
        assert state.difficulty == pytest.approx(2.1183, abs=1e-3)

    def test_a_learning_step_never_lowers_stability(self):
        state = _DEFAULT.first()

        assert _DEFAULT.same_day(state).stability >= state.stability

    def test_each_review_lengthens_memory_and_more_the_lower_recall_was(self):
        state = MemoryState(10.0, 5.0)

        on_time = _DEFAULT.review(state, 0.9)
        late = _DEFAULT.review(state, 0.7)

        assert on_time.stability > state.stability
        assert late.stability > on_time.stability

    def test_the_documented_walk_from_new_to_type(self):
        # Review 3 two days in (S 2.3), review 4 at day 13 (S 11): the numbers the guide uses.
        state = _DEFAULT.first()
        interval = _DEFAULT.interval(state.stability)
        state = _DEFAULT.review(
            state, _DEFAULT.retrievability(state.stability, interval)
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
            learning_steps=1,
        )

        assert read.weights == tuple(params) and read.decay == params[20]
        assert (read.desired_retention, read.maximum_interval, read.learning_steps) == (
            0.85,
            365,
            1,
        )

    @pytest.mark.parametrize("count", [17, 19])
    def test_an_older_set_is_read_with_its_own_curve(self, count):
        read = Scheduling.of(
            params=DEFAULT_WEIGHTS[:count],
            desired_retention=0.9,
            maximum_interval=36500,
            learning_steps=2,
        )

        assert len(read.weights) == 21 and read.decay == 0.5
        # No short-term power: a learning step keeps stability as it was.
        state = FsrsModel(read).first()
        assert FsrsModel(read).same_day(state).stability >= state.stability

    def test_a_fsrs_4_5_set_has_its_difficulty_start_converted(self):
        legacy = list(DEFAULT_WEIGHTS[:17])
        legacy[4], legacy[5], legacy[6] = 4.93, 0.94, 2.0

        read = Scheduling.of(
            params=legacy,
            desired_retention=0.9,
            maximum_interval=36500,
            learning_steps=2,
        )

        # Unconverted, 4.93 - e^(2 * 0.94) + 1 is below the floor and reads as 1.
        assert FsrsModel(read).first().difficulty == pytest.approx(5.366, abs=1e-3)
        assert read.weights[6] == pytest.approx(2.5)
        assert read.weights[:4] == tuple(legacy[:4])

    def test_what_cannot_be_read_is_the_default(self):
        read = Scheduling.of(
            params=[1.0, 2.0],
            desired_retention=0,
            maximum_interval=0,
            learning_steps=-1,
        )

        assert read.weights == DEFAULT_WEIGHTS
        assert (read.desired_retention, read.maximum_interval) == (0.9, 36500)
        assert read.learning_steps == 0
