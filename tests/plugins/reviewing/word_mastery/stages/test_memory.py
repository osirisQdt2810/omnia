"""Pure memory rules: the forgetting curve a card's chance of recall is read from."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.stages.memory import (
    DEFAULT_DECAY,
    CardState,
    Recall,
)
from tests.plugins.reviewing.word_mastery.stages.memory_fakes import card_memory


class TestRecall:
    @pytest.mark.parametrize("decay", [0.5, 0.154, 0.3])
    def test_stability_is_the_day_recall_reaches_ninety_percent(self, decay):
        # The defining property of S, for any decay — the curve's anchor.
        assert Recall(25.0, 25.0, decay).retrievability == pytest.approx(0.9)

    def test_just_reviewed_is_certain(self):
        assert Recall(10.0, 0.0).retrievability == pytest.approx(1.0)

    @pytest.mark.parametrize(
        ("stability", "elapsed", "decay", "expected"),
        [
            # FSRS-4.5: R = (1 + 19/81 * t/S) ** -0.5
            (1.0, 10.0, 0.5, 0.546711),
            (30.0, 60.0, 0.5, 0.825029),
            (30.0, 400.0, 0.5, 0.492213),
            # FSRS-6 with the decay Anki stores on the user's cards
            (30.0, 60.0, 0.154, 0.845914),
            (30.0, 300.0, 0.154, 0.692983),
        ],
    )
    def test_matches_the_fsrs_curve(self, stability, elapsed, decay, expected):
        recall = Recall(stability, elapsed, decay)
        assert recall.retrievability == pytest.approx(expected, abs=1e-6)

    def test_nothing_learned_reads_zero(self):
        assert Recall(0.0, 5.0).retrievability == 0.0

    def test_of_falls_back_to_the_interval_without_a_memory_state(self):
        recall = Recall.of(stability_days=None, ivl_days=12, elapsed_days=3, decay=None)
        assert recall == Recall(12.0, 3.0, DEFAULT_DECAY)

    def test_of_prefers_fsrs_stability_and_decay(self):
        recall = Recall.of(
            stability_days=40.0, ivl_days=12, elapsed_days=5, decay=0.154
        )
        assert recall == Recall(40.0, 5.0, 0.154)

    def test_of_reads_unknown_elapsed_as_just_reviewed_and_negative_decay_by_size(self):
        recall = Recall.of(
            stability_days=10.0, ivl_days=0, elapsed_days=None, decay=-0.2
        )
        assert recall == Recall(10.0, 0.0, 0.2)


class TestCardMemory:
    def test_new_learning_and_lapsed_cards(self):
        assert card_memory(0, 0, state=CardState.NEW).is_new
        assert card_memory(5, 1, state=CardState.RELEARNING).unsettled
        assert card_memory(5, 1, lapsed=True).unsettled
        assert not card_memory(5, 1).unsettled
