"""Pure word-mastery rules: the forgetting curve, stages, word strength, the relation gate."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.word_mastery.domain.formats import (
    FormatPolicy,
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.word_mastery.domain.memory import (
    DEFAULT_DECAY,
    CardMastery,
    CardMemory,
    CardState,
    MasteryPolicy,
    MasteryReport,
    MasteryStage,
    Recall,
    WordMastery,
)
from omnia.plugins.word_mastery.domain.relations import RelationAction, RelationGate
from omnia.plugins.word_mastery.domain.roles import NoteTypeRoles


def _memory(
    stability: float,
    elapsed: float,
    *,
    decay: float = DEFAULT_DECAY,
    state: CardState = CardState.REVIEW,
    lapsed: bool = False,
    last: MasteryStage | None = None,
) -> CardMemory:
    return CardMemory(
        state=state,
        recall=Recall(stability, elapsed, decay),
        lapsed_this_session=lapsed,
        last_stage=last,
    )


def _elapsed_for(target_r: float, stability: float, decay: float = 0.5) -> float:
    """Days after which a card of ``stability`` reads ``target_r`` (the curve, inverted)."""
    factor = 0.9 ** (-1 / decay) - 1
    return (target_r ** (-1 / decay) - 1) * stability / factor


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
        assert self.policy.stage(_memory(stability, elapsed)) is stage

    def test_return_after_a_break_is_demoted(self):
        # The case the feature exists for: a TRANSFER word left alone for two months. Its
        # interval would still say "well known"; its recall says otherwise.
        on_time = _memory(30.0, 30.0)
        after_break = _memory(30.0, 60.0)

        assert self.policy.stage(on_time) is MasteryStage.TRANSFER
        assert self.policy.stage(after_break) is MasteryStage.USAGE

    def test_a_long_break_resets_to_meaning(self):
        assert self.policy.stage(_memory(30.0, 400.0)) is MasteryStage.MEANING

    def test_demote_below_drops_one_stage_from_what_the_gates_gave(self):
        # Gates lowered below demote_below, so the demotion is what decides.
        policy = MasteryPolicy(usage_retrievability=0.5, transfer_retrievability=0.6)
        memory = _memory(
            30.0, _elapsed_for(0.65, 30.0)
        )  # R 0.65: TRANSFER by the gates

        assert policy.stage(memory) is MasteryStage.USAGE

    @pytest.mark.parametrize(
        "state", [CardState.NEW, CardState.LEARNING, CardState.RELEARNING]
    )
    def test_new_and_learning_cards_are_meaning(self, state):
        assert (
            self.policy.stage(_memory(60.0, 1.0, state=state)) is MasteryStage.MEANING
        )

    def test_a_lapse_this_session_is_meaning_whatever_the_numbers(self):
        assert (
            self.policy.stage(_memory(60.0, 1.0, lapsed=True)) is MasteryStage.MEANING
        )

    def test_assess_carries_the_numbers(self):
        mastery = self.policy.assess(_memory(30.0, 30.0))
        assert mastery.stage is MasteryStage.TRANSFER
        assert mastery.retrievability == pytest.approx(0.9)
        assert mastery.stability_days == 30.0


class TestHysteresis:
    policy = MasteryPolicy(margin=0.03)

    def test_climbing_needs_the_bar_plus_the_margin(self):
        just_over = _memory(30.0, _elapsed_for(0.86, 30.0), last=MasteryStage.USAGE)
        clear = _memory(30.0, _elapsed_for(0.89, 30.0), last=MasteryStage.USAGE)

        assert self.policy.stage(just_over) is MasteryStage.USAGE
        assert self.policy.stage(clear) is MasteryStage.TRANSFER

    def test_staying_needs_only_the_bar_minus_the_margin(self):
        just_under = _memory(30.0, _elapsed_for(0.83, 30.0), last=MasteryStage.TRANSFER)
        well_under = _memory(30.0, _elapsed_for(0.81, 30.0), last=MasteryStage.TRANSFER)

        assert self.policy.stage(just_under) is MasteryStage.TRANSFER
        assert self.policy.stage(well_under) is MasteryStage.USAGE

    def test_no_recorded_stage_meets_the_plain_bar(self):
        memory = _memory(30.0, _elapsed_for(0.86, 30.0))
        assert self.policy.stage(memory) is MasteryStage.TRANSFER

    def test_a_card_hovering_at_the_bar_does_not_flip_back_and_forth(self):
        # Alternate days around R = 0.85: once shown at USAGE it stays; once at TRANSFER, too.
        above, below = _elapsed_for(0.86, 30.0), _elapsed_for(0.84, 30.0)
        for last in (MasteryStage.USAGE, MasteryStage.TRANSFER):
            stages = {
                self.policy.stage(_memory(30.0, t, last=last)) for t in (above, below)
            }
            assert stages == {last}


class TestFormatPolicy:
    formats = FormatPolicy()

    @pytest.mark.parametrize(
        ("target_r", "expected"),
        [
            (0.70, RecallFormat.CHOICE),
            (0.75, RecallFormat.CUED),
            (0.85, RecallFormat.CUED),
            (0.90, RecallFormat.PRODUCE),
            (0.99, RecallFormat.PRODUCE),
        ],
    )
    def test_format_follows_recall(self, target_r, expected):
        # Nudged just past each value so float error cannot land a boundary on the wrong side.
        elapsed = max(0.0, _elapsed_for(target_r, 10.0) - 1e-9)
        assert self.formats.format_for(_memory(10.0, elapsed)) is expected

    @pytest.mark.parametrize("state", [CardState.NEW, CardState.LEARNING])
    def test_new_and_learning_cards_get_choice(self, state):
        assert (
            self.formats.format_for(_memory(30.0, 0.0, state=state))
            is RecallFormat.CHOICE
        )


class TestWordMastery:
    policy = MasteryPolicy()

    def test_the_weakest_core_card_decides(self):
        strong = _memory(40.0, 1.0)  # TRANSFER, R ~1
        weak = _memory(5.0, 1.0)  # USAGE, S 5

        word = WordMastery.of(self.policy, [strong, weak])

        assert word.stage is MasteryStage.USAGE
        assert word.stability_days == 5.0
        assert word.retrievability == pytest.approx(weak.recall.retrievability)
        assert word.truth is None

    def test_new_core_cards_are_ignored_while_one_is_studied(self):
        studied = _memory(40.0, 1.0)
        new = _memory(0.0, 0.0, state=CardState.NEW)

        assert (
            WordMastery.of(self.policy, [studied, new]).stage is MasteryStage.TRANSFER
        )

    def test_nothing_studied_is_unknown(self):
        new = _memory(0.0, 0.0, state=CardState.NEW)
        assert WordMastery.of(self.policy, [new]) == WordMastery.unknown()

    def test_a_reviewed_truth_card_speaks_for_the_word(self):
        # Auto-flipped core cards say TRANSFER; the typed card says the word is shaky.
        inflated = _memory(60.0, 1.0)
        truth = _memory(5.0, 1.0)

        word = WordMastery.of(self.policy, [inflated], [truth])

        assert word.stage is MasteryStage.USAGE
        assert word.stability_days == 5.0
        assert word.truth is not None
        assert word.truth.stage is MasteryStage.USAGE

    def test_an_unreviewed_truth_card_falls_back_to_the_core(self):
        core = _memory(60.0, 1.0)
        new_truth = _memory(0.0, 0.0, state=CardState.NEW)

        word = WordMastery.of(self.policy, [core], [new_truth])

        assert word.stage is MasteryStage.TRANSFER
        assert word.truth is None

    def test_a_relearning_card_unsettles_the_word(self):
        word = WordMastery.of(
            self.policy,
            [_memory(60.0, 1.0), _memory(3.0, 0.0, state=CardState.RELEARNING)],
        )
        assert word.unsettled is True


class TestRelationGate:
    gate = RelationGate()

    @staticmethod
    def _word(stability: float, r: float, *, unsettled: bool = False) -> WordMastery:
        return WordMastery(MasteryStage.TRANSFER, r, stability, unsettled)

    def test_a_secure_word_unlocks(self):
        decision = self.gate.decide(self._word(25.0, 0.9), released=False)
        assert decision is RelationAction.UNLOCK

    @pytest.mark.parametrize(
        ("stability", "r"), [(20.0, 0.95), (25.0, 0.84)]
    )  # one bar missed each
    def test_a_word_short_of_the_bar_stays_locked(self, stability, r):
        decision = self.gate.decide(self._word(stability, r), released=False)
        assert decision is RelationAction.LOCK

    def test_an_unsettled_word_never_unlocks(self):
        decision = self.gate.decide(
            self._word(40.0, 0.99, unsettled=True), released=False
        )
        assert decision is RelationAction.LOCK

    def test_a_released_word_holding_up_is_kept(self):
        # Below the unlock bar but above the hold bar: the gap that stops flip-flopping.
        decision = self.gate.decide(self._word(10.0, 0.82), released=True)
        assert decision is RelationAction.KEEP

    def test_a_released_word_after_a_break_is_held_back(self):
        decision = self.gate.decide(self._word(30.0, 0.75), released=True)
        assert decision is RelationAction.HOLD

    def test_a_released_word_just_failed_is_held_back(self):
        decision = self.gate.decide(
            self._word(30.0, 0.95, unsettled=True), released=True
        )
        assert decision is RelationAction.HOLD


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


_C, _Q, _P = RecallFormat.CHOICE, RecallFormat.CUED, RecallFormat.PRODUCE


class TestSupportedFormats:
    def test_all_three_by_default(self):
        assert SupportedFormats().values() == ["choice", "cued", "produce"]
        for wanted in (_C, _Q, _P):
            assert SupportedFormats().fit(wanted) is wanted

    @pytest.mark.parametrize(
        ("supported", "wanted", "shown"),
        [
            # from choice: step up — cued, then produce
            ({_Q, _P}, _C, _Q),
            ({_P}, _C, _P),
            # from produce: step down — cued, then choice
            ({_C, _Q}, _P, _Q),
            ({_C}, _P, _C),
            # cued with both neighbours: the easier one
            ({_C, _P}, _Q, _C),
            ({_P}, _Q, _P),
            # supported: shown as wanted
            ({_C, _Q}, _C, _C),
            ({_Q, _P}, _P, _P),
        ],
    )
    def test_the_nearest_supported_format_is_shown(self, supported, wanted, shown):
        assert SupportedFormats(frozenset(supported)).fit(wanted) is shown

    @pytest.mark.parametrize("only", [_C, _Q, _P])
    def test_a_single_format_is_always_shown(self, only):
        formats = SupportedFormats(frozenset({only}))
        assert {formats.fit(wanted) for wanted in (_C, _Q, _P)} == {only}

    @pytest.mark.parametrize(
        "stored", [None, "cued", [], ["speak"], [1, {"x": 1}], {"cued": True}]
    )
    def test_an_absent_or_unreadable_list_means_every_format(self, stored):
        assert SupportedFormats.of(stored) == SupportedFormats()

    def test_unknown_values_are_ignored_beside_known_ones(self):
        formats = SupportedFormats.of(["produce", "speak", "cued"])
        assert formats.values() == ["cued", "produce"]


class TestNoteTypeRoles:
    def test_unset_core_means_every_non_relation_template(self):
        roles = NoteTypeRoles.of(relation=["Synonym"])
        assert roles.is_core("Definition")
        assert not roles.is_core("Synonym")

    def test_an_explicit_empty_core_means_none(self):
        roles = NoteTypeRoles.of(core=[], relation=["Synonym"])
        assert not roles.is_core("Definition")

    def test_an_explicit_empty_truth_is_not_defaulted(self):
        roles = NoteTypeRoles.of(truth=[])
        assert roles.with_default_truth(["Typed"]) is roles
        assert not roles.is_truth("Typed")

    def test_a_template_in_both_lists_is_a_relation(self):
        roles = NoteTypeRoles.of(core=["Synonym"], relation=["Synonym"])
        assert roles.is_relation("Synonym")
        assert not roles.is_core("Synonym")

    def test_default_truth_fills_only_when_none_configured(self):
        unset = NoteTypeRoles.of(relation=["Synonym"])
        configured = NoteTypeRoles.of(truth=["Mean->Word"])

        filled = unset.with_default_truth(["Typed", "Synonym"])

        assert filled.truth_templates == frozenset(
            {"Typed"}
        )  # never a relation template
        assert configured.with_default_truth(["Typed"]) is configured
