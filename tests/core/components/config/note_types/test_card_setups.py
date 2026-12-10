"""One note type's entry of a per-card map, read by card template (pure, ADR-095)."""

from __future__ import annotations

from omnia.core.components.config.note_types import ALL_CARDS, CardSetups


class TestReadingAnEntry:
    def test_its_cards_are_its_setups(self):
        setups = CardSetups.of({"cards": {"m2w": {"k": 1}, "bad": "x"}})

        assert setups.setups == {"m2w": {"k": 1}}
        assert not setups.legacy and not setups.all_cards

    def test_an_entry_from_before_cards_is_all_cards(self):
        setups = CardSetups.of({"answer_fields": "Back"})

        assert setups.setups == {ALL_CARDS: {"answer_fields": "Back"}}
        assert setups.legacy and setups.all_cards

    def test_anything_else_ticks_nothing(self):
        assert CardSetups.of("odd").setups == {}
        assert CardSetups.of({"cards": "odd"}).setups == {}


class TestACardsSetup:
    def test_its_own_then_all_cards_then_none(self):
        own = CardSetups.of({"cards": {"m2w": {"k": 1}}})
        every = CardSetups.of({"cards": {ALL_CARDS: {"k": 2}}})

        assert own.for_template("m2w") == {"k": 1}
        assert own.for_template("w2m") is None
        assert every.for_template("w2m") == {"k": 2}
        assert every.for_template("") == {"k": 2}
