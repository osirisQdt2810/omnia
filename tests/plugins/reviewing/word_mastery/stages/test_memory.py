"""Pure word-mastery rules: the forgetting curve, stages, word strength, the template report."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.reviewing.word_mastery.stages.formats import RecallFormat
from omnia.plugins.reviewing.word_mastery.stages.memory import (
    DEFAULT_DECAY,
    CardMastery,
    CardState,
    MasteryPolicy,
    MasteryReport,
    MasteryStage,
    Recall,
    WordMastery,
)
from tests.plugins.reviewing.word_mastery.stages.memory_fakes import (
    card_memory,
    elapsed_for,
)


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


class TestMasteryPolicy:
    policy = MasteryPolicy()

    @pytest.mark.parametrize(
        ("stability", "elapsed", "stage"),
        [
            (2.0, 0.0, MasteryStage.MEANING),  # too young for USAGE
            (5.0, 1.0, MasteryStage.USAGE),  # S >= 4, R high
            (10.0, 10.0, MasteryStage.USAGE),  # R = 0.90, S < 21
            (30.0, 30.0, MasteryStage.TRANSFER),  # on its due day: R = 0.90
            (30.0, 60.0, MasteryStage.USAGE),  # R 0.825 misses TRANSFER's 0.85
            (5.0, 15.0, MasteryStage.MEANING),  # R 0.79 misses USAGE's 0.80
        ],
    )
    def test_stage_table(self, stability, elapsed, stage):
        assert self.policy.stage(card_memory(stability, elapsed)) is stage

    def test_return_after_a_break_is_demoted(self):
        # The case the feature exists for: a TRANSFER word left alone for two months. Its
        # interval would still say "well known"; its recall says otherwise.
        on_time = card_memory(30.0, 30.0)
        after_break = card_memory(30.0, 60.0)

        assert self.policy.stage(on_time) is MasteryStage.TRANSFER
        assert self.policy.stage(after_break) is MasteryStage.USAGE

    def test_a_long_break_resets_to_meaning(self):
        assert self.policy.stage(card_memory(30.0, 400.0)) is MasteryStage.MEANING

    def test_demote_below_drops_one_stage_from_what_the_gates_gave(self):
        # Gates lowered below demote_below, so the demotion is what decides.
        policy = MasteryPolicy(usage_retrievability=0.5, transfer_retrievability=0.6)
        memory = card_memory(
            30.0, elapsed_for(0.65, 30.0)
        )  # R 0.65: TRANSFER by the gates

        assert policy.stage(memory) is MasteryStage.USAGE

    @pytest.mark.parametrize(
        "state", [CardState.NEW, CardState.LEARNING, CardState.RELEARNING]
    )
    def test_new_and_learning_cards_are_meaning(self, state):
        assert (
            self.policy.stage(card_memory(60.0, 1.0, state=state))
            is MasteryStage.MEANING
        )

    def test_a_lapse_this_session_is_meaning_whatever_the_numbers(self):
        assert (
            self.policy.stage(card_memory(60.0, 1.0, lapsed=True))
            is MasteryStage.MEANING
        )

    def test_assess_carries_the_numbers(self):
        mastery = self.policy.assess(card_memory(30.0, 30.0))
        assert mastery.stage is MasteryStage.TRANSFER
        assert mastery.retrievability == pytest.approx(0.9)
        assert mastery.stability_days == 30.0


class TestHysteresis:
    policy = MasteryPolicy(margin=0.03)

    def test_climbing_needs_the_bar_plus_the_margin(self):
        just_over = card_memory(30.0, elapsed_for(0.86, 30.0), last=MasteryStage.USAGE)
        clear = card_memory(30.0, elapsed_for(0.89, 30.0), last=MasteryStage.USAGE)

        assert self.policy.stage(just_over) is MasteryStage.USAGE
        assert self.policy.stage(clear) is MasteryStage.TRANSFER

    def test_staying_needs_only_the_bar_minus_the_margin(self):
        just_under = card_memory(
            30.0, elapsed_for(0.83, 30.0), last=MasteryStage.TRANSFER
        )
        well_under = card_memory(
            30.0, elapsed_for(0.81, 30.0), last=MasteryStage.TRANSFER
        )

        assert self.policy.stage(just_under) is MasteryStage.TRANSFER
        assert self.policy.stage(well_under) is MasteryStage.USAGE

    def test_no_recorded_stage_meets_the_plain_bar(self):
        memory = card_memory(30.0, elapsed_for(0.86, 30.0))
        assert self.policy.stage(memory) is MasteryStage.TRANSFER

    def test_a_card_hovering_at_the_bar_does_not_flip_back_and_forth(self):
        # Alternate days around R = 0.85: once shown at USAGE it stays; once at TRANSFER, too.
        above, below = elapsed_for(0.86, 30.0), elapsed_for(0.84, 30.0)
        for last in (MasteryStage.USAGE, MasteryStage.TRANSFER):
            stages = {
                self.policy.stage(card_memory(30.0, t, last=last))
                for t in (above, below)
            }
            assert stages == {last}


class TestWordMastery:
    policy = MasteryPolicy()

    def test_the_weakest_core_card_decides(self):
        strong = card_memory(40.0, 1.0)  # TRANSFER, R ~1
        weak = card_memory(5.0, 1.0)  # USAGE, S 5

        word = WordMastery.of(self.policy, [strong, weak])

        assert word.stage is MasteryStage.USAGE
        assert word.stability_days == 5.0
        assert word.retrievability == pytest.approx(weak.recall.retrievability)
        assert word.truth is None

    def test_new_core_cards_are_ignored_while_one_is_studied(self):
        studied = card_memory(40.0, 1.0)
        new = card_memory(0.0, 0.0, state=CardState.NEW)

        assert (
            WordMastery.of(self.policy, [studied, new]).stage is MasteryStage.TRANSFER
        )

    def test_nothing_studied_is_unknown(self):
        new = card_memory(0.0, 0.0, state=CardState.NEW)
        assert WordMastery.of(self.policy, [new]) == WordMastery.unknown()

    def test_a_reviewed_truth_card_speaks_for_the_word(self):
        # Auto-flipped core cards say TRANSFER; the typed card says the word is shaky.
        inflated = card_memory(60.0, 1.0)
        truth = card_memory(5.0, 1.0)

        word = WordMastery.of(self.policy, [inflated], [truth])

        assert word.stage is MasteryStage.USAGE
        assert word.stability_days == 5.0
        assert word.truth is not None
        assert word.truth.stage is MasteryStage.USAGE

    def test_an_unreviewed_truth_card_falls_back_to_the_core(self):
        core = card_memory(60.0, 1.0)
        new_truth = card_memory(0.0, 0.0, state=CardState.NEW)

        word = WordMastery.of(self.policy, [core], [new_truth])

        assert word.stage is MasteryStage.TRANSFER
        assert word.truth is None

    def test_a_relearning_card_unsettles_the_word(self):
        word = WordMastery.of(
            self.policy,
            [card_memory(60.0, 1.0), card_memory(3.0, 0.0, state=CardState.RELEARNING)],
        )
        assert word.unsettled is True


class TestMasteryReport:
    def test_payload_shape(self):
        truth = CardMastery(MasteryStage.USAGE, 0.912345, 9.0)
        report = MasteryReport(
            card=CardMastery(MasteryStage.TRANSFER, 0.876543, 33.333),
            word=WordMastery(MasteryStage.USAGE, 0.812345, 9.0, False, truth),
            format=RecallFormat.CUED,
            auto_flip_active=True,
            card_id=1234,
            reps=7,
            lapses=2,
        )

        payload = report.payload()

        assert payload == {
            "card_id": 1234,
            "stage": "transfer",
            "stage_index": 2,
            "retrievability": 0.8765,
            "stability_days": 33.33,
            "format": "cued",
            "word_stage": "usage",
            "word_retrievability": 0.8123,
            "truth_stage": "usage",
            "truth_retrievability": 0.9123,
            "auto_flip_active": True,
            "reps": 7,
            "lapses": 2,
            "format_wanted": "cued",
        }
        json.dumps(payload)  # template-bound: must serialize

    def test_format_wanted_is_what_memory_suggested(self):
        report = MasteryReport(
            card=CardMastery(MasteryStage.MEANING, 0.6, 5.0),
            word=WordMastery.unknown(),
            format=RecallFormat.CUED,
            format_wanted=RecallFormat.CHOICE,
        )

        payload = report.payload()

        assert (payload["format"], payload["format_wanted"]) == ("cued", "choice")

    def test_no_reviewed_truth_card_is_null(self):
        report = MasteryReport(
            card=CardMastery(MasteryStage.MEANING, 0.0, 0.0),
            word=WordMastery.unknown(),
            format=RecallFormat.CHOICE,
        )
        payload = report.payload()
        assert payload["truth_stage"] is None
        assert payload["truth_retrievability"] is None
        assert payload["auto_flip_active"] is False
        assert (payload["reps"], payload["lapses"]) == (0, 0)
