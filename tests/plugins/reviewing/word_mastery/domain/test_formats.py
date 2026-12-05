"""How a card is asked: the format its recall calls for, and the formats its templates show."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.domain.formats import (
    FormatPolicy,
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.reviewing.word_mastery.domain.memory import CardState
from tests.plugins.reviewing.word_mastery.domain.memory_fakes import (
    card_memory,
    elapsed_for,
)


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
        elapsed = max(0.0, elapsed_for(target_r, 10.0) - 1e-9)
        assert self.formats.format_for(card_memory(10.0, elapsed)) is expected

    @pytest.mark.parametrize("state", [CardState.NEW, CardState.LEARNING])
    def test_new_and_learning_cards_get_choice(self, state):
        assert (
            self.formats.format_for(card_memory(30.0, 0.0, state=state))
            is RecallFormat.CHOICE
        )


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
