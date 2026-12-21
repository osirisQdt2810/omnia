"""The stored override map of a feature's section: read leniently, written by merging."""

from __future__ import annotations

import pytest

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
    OverrideEntry,
)

_KNOWN = frozenset({"delay", "mode"})


def _stored() -> dict:
    return {
        "42": {"name": "Basic", "values": {"delay": 5.0}, "colour": "blue"},
        "7": {"name": "Vocab", "values": {"mode": "semi_auto", "future": 1}},
    }


class TestLenientReads:
    def test_a_map_that_is_not_a_table_is_no_map(self):
        overrides = NoteTypeOverrides(["not", "a", "map"])
        assert overrides.entries() == [] and overrides.raw() == {}

    def test_of_section_reads_the_overrides_key(self):
        overrides = NoteTypeOverrides.of_section({OVERRIDES_KEY: _stored(), "x": 1})
        assert overrides.values_for(42) == {"delay": 5.0}

    def test_an_entry_or_values_that_are_not_tables_count_as_no_entry(self):
        overrides = NoteTypeOverrides(
            {
                "1": "junk",
                "2": {"name": "B", "values": [1]},
                "3": {"name": 5, "values": {}},
                "4": {"name": "D"},
            }
        )
        assert [e.note_type_id for e in overrides.entries()] == ["3"]
        assert overrides.values_for(1) == {} and overrides.values_for("2") == {}
        assert not overrides.has(1) and overrides.has(3)

    def test_the_note_type_level_needs_a_values_table(self):
        assert not NoteTypeOverrides({"4": {"name": "D"}}).has(4)

    def test_entries_carry_their_name_and_values(self):
        entries = NoteTypeOverrides(_stored()).entries()
        assert entries[0] == OverrideEntry("42", "Basic", {"delay": 5.0})

    def test_a_missing_note_type_has_no_values(self):
        assert NoteTypeOverrides(_stored()).values_for(99) == {}


class TestMergingWrites:
    def test_with_entry_keeps_other_entries_and_unknown_keys(self):
        result = NoteTypeOverrides(_stored()).with_entry(
            7, "Vocab EN", {"delay": 1.0}, known=_KNOWN
        )
        assert result["42"] == _stored()["42"]
        # "mode" is known and not posted: dropped; "future" is not known: kept.
        assert result["7"] == {
            "name": "Vocab EN",
            "values": {"future": 1, "delay": 1.0},
        }

    def test_with_entry_keeps_an_entrys_own_unknown_keys(self):
        result = NoteTypeOverrides(_stored()).with_entry(
            42, "Basic", {"delay": 2.0}, known=_KNOWN
        )
        assert result["42"]["colour"] == "blue"

    def test_with_entry_adds_a_new_note_type(self):
        result = NoteTypeOverrides({}).with_entry(5, "New", {"mode": "a"}, known=_KNOWN)
        assert result == {"5": {"name": "New", "values": {"mode": "a"}}}

    def test_without_drops_only_that_entry(self):
        result = NoteTypeOverrides(_stored()).without(42)
        assert set(result) == {"7"}

    def test_raw_is_a_deep_copy(self):
        stored = _stored()
        overrides = NoteTypeOverrides(stored)
        raw = overrides.raw()
        raw["42"]["values"]["delay"] = 99
        assert overrides.values_for(42) == {"delay": 5.0}
        assert NoteTypeOverrides(overrides.raw()).raw() == stored


def _carded() -> dict:
    return {
        "42": {
            "name": "Vocab",
            "values": {"delay": 5.0, "mode": "auto"},
            "cards": {
                "word2mean": {"values": {"delay": 1.0, "mode": "auto"}, "tag": "x"},
                "mean2word": {"values": {"delay": 2.0, "mode": "auto"}},
            },
        },
        "7": {"name": "Cloze", "cards": {"c1": {"values": {"delay": 9.0}}}},
    }


class TestCardScopes:
    def test_a_cards_values_are_read_under_its_note_type(self):
        overrides = NoteTypeOverrides(_carded())
        assert overrides.values_for(42, "word2mean") == {"delay": 1.0, "mode": "auto"}
        assert overrides.values_for(42) == {"delay": 5.0, "mode": "auto"}
        assert overrides.values_for(42, "nope") == {}

    def test_an_entry_with_only_cards_does_not_store_the_note_type(self):
        overrides = NoteTypeOverrides(_carded())
        assert not overrides.has(7) and overrides.has(7, "c1")

    def test_cards_of_lists_the_readable_cards_in_stored_order(self):
        assert NoteTypeOverrides(_carded()).cards_of(42) == ["word2mean", "mean2word"]
        assert NoteTypeOverrides(_carded()).cards_of(99) == []

    def test_entries_carry_the_card(self):
        entries = NoteTypeOverrides(_carded()).entries()
        assert [(e.note_type_id, e.card) for e in entries] == [
            ("42", ""),
            ("42", "word2mean"),
            ("42", "mean2word"),
            ("7", "c1"),
        ]
        assert entries[3].name == "Cloze"

    def test_malformed_cards_read_as_absent_and_are_kept_on_write(self):
        stored = {
            "1": {"name": "A", "values": {}, "cards": ["junk"]},
            "2": {"name": "B", "cards": {"x": "junk", "y": {"values": 3}, "z": {}}},
        }
        overrides = NoteTypeOverrides(stored)
        assert overrides.cards_of(1) == [] and overrides.cards_of(2) == []
        assert [(e.note_type_id, e.card) for e in overrides.entries()] == [("1", "")]
        result = overrides.with_entry(2, "B", {"delay": 1.0}, known=_KNOWN, card="w")
        assert result["2"]["cards"]["x"] == "junk" and result["2"]["cards"]["z"] == {}
        assert result["1"] == stored["1"]

    def test_a_card_save_onto_unreadable_cards_is_refused_and_keeps_them(self):
        stored = {"1": {"name": "A", "values": {}, "cards": ["junk"]}}
        overrides = NoteTypeOverrides(stored)
        with pytest.raises(ValueError):
            overrides.with_entry(1, "A", {"delay": 1.0}, known=_KNOWN, card="w")
        assert overrides.raw() == stored
        result = overrides.with_entry(1, "A", {"delay": 1.0}, known=_KNOWN)
        assert result["1"]["cards"] == ["junk"]

    def test_with_entry_on_a_card_keeps_the_note_type_and_the_other_cards(self):
        result = NoteTypeOverrides(_carded()).with_entry(
            42, "Vocab", {"delay": 3.0}, known=_KNOWN, card="word2mean"
        )
        assert result["42"]["values"] == _carded()["42"]["values"]
        assert (
            result["42"]["cards"]["mean2word"] == _carded()["42"]["cards"]["mean2word"]
        )
        assert result["42"]["cards"]["word2mean"] == {
            "values": {"delay": 3.0},
            "tag": "x",
        }

    def test_with_entry_on_the_note_type_keeps_its_cards(self):
        result = NoteTypeOverrides(_carded()).with_entry(
            42, "Vocab", {"delay": 3.0}, known=_KNOWN
        )
        assert result["42"]["cards"] == _carded()["42"]["cards"]
        assert result["42"]["values"] == {"delay": 3.0}

    def test_with_entry_adds_a_card_to_a_new_note_type(self):
        result = NoteTypeOverrides({}).with_entry(
            5, "New", {"mode": "a"}, known=_KNOWN, card="front"
        )
        assert result == {
            "5": {"name": "New", "cards": {"front": {"values": {"mode": "a"}}}}
        }

    def test_without_a_card_drops_only_that_card(self):
        result = NoteTypeOverrides(_carded()).without(42, "word2mean")
        assert list(result["42"]["cards"]) == ["mean2word"]
        assert result["42"]["values"] == _carded()["42"]["values"]

    def test_without_the_last_card_of_a_cards_only_entry_drops_the_entry(self):
        result = NoteTypeOverrides(_carded()).without(7, "c1")
        assert "7" not in result

    def test_without_the_last_card_keeps_a_stored_note_type(self):
        overrides = NoteTypeOverrides(
            NoteTypeOverrides(_carded()).without(42, "word2mean")
        )
        result = overrides.without(42, "mean2word")
        assert "cards" not in result["42"] and result["42"]["values"]

    def test_without_the_note_type_drops_its_cards_too(self):
        assert set(NoteTypeOverrides(_carded()).without(42)) == {"7"}

    def test_without_a_card_of_a_missing_or_malformed_entry_changes_nothing(self):
        stored = {"1": "junk"}
        assert NoteTypeOverrides(stored).without(1, "x") == stored
        assert NoteTypeOverrides(stored).without(2, "x") == stored


def _switched() -> dict:
    """Note type 42 is off; its card "back" is on of its own; "front" follows it."""
    return {
        "42": {
            "name": "Vocab",
            "values": {"delay": 5.0},
            "enabled": False,
            "cards": {
                "front": {"values": {"delay": 1.0}},
                "back": {"values": {"delay": 2.0}, "enabled": True},
            },
        },
        "7": {"name": "Basic", "values": {"delay": 3.0}},
    }


class TestSwitch:
    def test_a_card_bool_wins_else_the_note_types_switch_else_on(self):
        overrides = NoteTypeOverrides(_switched())
        assert overrides.enabled(42) is False
        assert overrides.enabled(42, "front") is False
        assert overrides.enabled(42, "back") is True
        assert overrides.enabled(42, "unknown card") is False
        assert overrides.enabled(7) is True and overrides.enabled(7, "x") is True
        assert overrides.enabled(99) is True

    def test_only_a_literal_bool_on_a_stored_scope_counts(self):
        overrides = NoteTypeOverrides(
            {
                "1": {"name": "A", "values": {}, "enabled": 0},
                "2": {"name": "B", "values": {}, "enabled": "false"},
                "3": {"name": "C", "enabled": False, "cards": {"c": {"values": {}}}},
                "4": {
                    "name": "D",
                    "values": {},
                    "enabled": False,
                    "cards": {"c": {"values": {}, "enabled": "yes"}},
                },
            }
        )
        assert overrides.enabled(1) and overrides.enabled(2)
        assert overrides.enabled(3) and overrides.enabled(3, "c")
        assert overrides.enabled(4, "c") is False

    def test_entries_carry_their_own_switch(self):
        entries = {
            (e.note_type_id, e.card): e.enabled
            for e in NoteTypeOverrides(_switched()).entries()
        }
        assert entries == {
            ("42", ""): False,
            ("42", "front"): None,
            ("42", "back"): True,
            ("7", ""): None,
        }

    def test_a_note_type_off_stores_false_and_on_removes_the_key(self):
        overrides = NoteTypeOverrides(_switched())
        off = overrides.with_enabled(7, False)
        assert off["7"] == {"name": "Basic", "values": {"delay": 3.0}, "enabled": False}
        on = NoteTypeOverrides(off).with_enabled("7", True)
        assert on["7"] == {"name": "Basic", "values": {"delay": 3.0}}
        assert on["42"] == _switched()["42"]

    def test_a_card_stores_a_bool_only_where_it_differs_from_its_note_type(self):
        overrides = NoteTypeOverrides(_switched())
        same = overrides.with_enabled(42, False, card="back")
        assert same["42"]["cards"]["back"] == {"values": {"delay": 2.0}}
        differs = overrides.with_enabled(42, True, card="front")
        assert differs["42"]["cards"]["front"] == {
            "values": {"delay": 1.0},
            "enabled": True,
        }
        assert differs["42"]["enabled"] is False
        assert differs["42"]["cards"]["back"]["enabled"] is True

    def test_a_card_of_a_note_type_on_stores_only_off(self):
        stored = {"7": {"name": "B", "values": {}, "cards": {"c": {"values": {}}}}}
        off = NoteTypeOverrides(stored).with_enabled(7, False, card="c")
        assert off["7"]["cards"]["c"] == {"values": {}, "enabled": False}
        back = NoteTypeOverrides(off).with_enabled(7, True, card="c")
        assert back == stored

    def test_a_note_type_switch_drops_the_card_bools_that_now_agree(self):
        # Vocab off with "back" on of its own; switching Vocab on makes "back" agree.
        on = NoteTypeOverrides(_switched()).with_enabled(42, True)
        assert "enabled" not in on["42"]
        assert on["42"]["cards"]["back"] == {"values": {"delay": 2.0}}
        # Switched off again, "back" follows it: the learner's earlier "on" is not revived.
        off = NoteTypeOverrides(on).with_enabled(42, False)
        assert off["42"]["enabled"] is False
        assert off["42"]["cards"]["back"] == {"values": {"delay": 2.0}}
        assert NoteTypeOverrides(off).enabled(42, "back") is False

    def test_a_note_type_switch_keeps_the_card_bools_that_still_differ(self):
        cards = {"off": {"values": {}, "enabled": False}, "on": {"values": {}}}
        stored = {"7": {"name": "B", "values": {}, "cards": cards}}
        off = NoteTypeOverrides(stored).with_enabled(7, False)
        assert off["7"]["cards"]["off"] == {"values": {}}
        stored["7"]["enabled"] = False
        stored["7"]["cards"]["on"]["enabled"] = True
        still = NoteTypeOverrides(stored).with_enabled(7, False)
        assert still["7"]["cards"]["on"]["enabled"] is True

    def test_with_enabled_keeps_unknown_keys_and_is_a_deep_copy(self):
        stored = {"7": {"name": "B", "values": {"x": [1]}, "colour": "blue"}}
        result = NoteTypeOverrides(stored).with_enabled(7, False)
        assert result["7"]["colour"] == "blue"
        result["7"]["values"]["x"].append(2)
        assert stored["7"] == {"name": "B", "values": {"x": [1]}, "colour": "blue"}

    @pytest.mark.parametrize(
        ("stored", "card"),
        [
            ({}, ""),
            ({"1": {"name": "A", "cards": {"c": {"values": {}}}}}, ""),
            ({"1": {"name": "A", "values": {}}}, "c"),
            ({"1": {"name": "A", "values": {}, "cards": "junk"}}, "c"),
        ],
    )
    def test_only_a_stored_scope_is_switched(self, stored, card):
        with pytest.raises(ValueError):
            NoteTypeOverrides(stored).with_enabled(1, False, card=card)

    def test_with_entry_keeps_a_scopes_switch(self):
        overrides = NoteTypeOverrides(_switched())
        note_type = overrides.with_entry(42, "Vocab", {"delay": 9.0}, known=_KNOWN)
        assert note_type["42"]["enabled"] is False
        card = overrides.with_entry(
            42, "Vocab", {"delay": 9.0}, known=_KNOWN, card="back"
        )
        assert card["42"]["cards"]["back"]["enabled"] is True


class TestRunUnlisted:
    def test_of_section_reads_only_a_literal_false_as_off(self):
        for value, on in ((False, False), (True, True), ("no", True), (None, True)):
            section = {"run_unlisted": value} if value is not None else {}
            assert NoteTypeOverrides.of_section(section).run_unlisted is on

    def test_off_an_unlisted_note_type_is_off_and_a_listed_one_follows_its_switch(
        self,
    ):
        stored = {
            "1": {"name": "A", "values": {}},
            "2": {"name": "B", "values": {}, "enabled": False},
            "3": {"name": "C", "cards": {"c": {"values": {}}}},
        }
        overrides = NoteTypeOverrides(stored, run_unlisted=False)
        assert overrides.enabled(1) is True
        assert overrides.enabled(2) is False
        assert overrides.enabled(9) is False
        assert overrides.enabled(9, "c") is False
        # A stored card under a note type that is not stored is listed.
        assert overrides.enabled(3, "c") is True
        assert overrides.enabled(3, "other") is False

    def test_a_card_under_an_unlisted_note_type_stores_only_off(self):
        stored = {"3": {"name": "C", "cards": {"c": {"values": {}}}}}
        overrides = NoteTypeOverrides(stored, run_unlisted=False)
        off = overrides.with_enabled(3, False, card="c")
        assert off["3"]["cards"]["c"]["enabled"] is False
        on = NoteTypeOverrides(off, run_unlisted=False).with_enabled(3, True, card="c")
        assert on == stored
