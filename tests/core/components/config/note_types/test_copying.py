"""Copying one scope's own settings onto another scope (pure)."""

from __future__ import annotations

import pytest

from omnia.core.components.config.note_types import NoteTypeOverrides, Scope, ScopeCopy

_KNOWN = frozenset({"a", "b", "field"})


def _copier(stored) -> ScopeCopy:
    return ScopeCopy(NoteTypeOverrides(stored), _KNOWN)


class TestCopy:
    def test_a_note_types_values_become_a_cards(self):
        copier = _copier({"1": {"name": "One", "values": {"a": 1, "b": 2}}})

        stored = copier.copy(Scope("1"), Scope("2", "front"), "Two")

        assert stored["2"] == {
            "name": "Two",
            "cards": {"front": {"values": {"a": 1, "b": 2}}},
        }
        assert stored["1"]["values"] == {"a": 1, "b": 2}

    def test_a_cards_values_read_over_its_note_types(self):
        copier = _copier(
            {
                "1": {
                    "name": "One",
                    "values": {"a": 1, "b": 2},
                    "cards": {"c": {"values": {"b": 9}}},
                }
            }
        )

        assert copier.values_of(Scope("1", "c")) == {"a": 1, "b": 9}

    def test_a_card_source_copies_its_values_over_its_note_types(self):
        copier = _copier(
            {
                "1": {
                    "name": "One",
                    "values": {"a": 1, "b": 2},
                    "cards": {"c": {"values": {"b": 9}}},
                }
            }
        )

        stored = copier.copy(Scope("1", "c"), Scope("2"), "Two")

        assert stored["2"] == {"name": "Two", "values": {"a": 1, "b": 9}}

    def test_a_card_target_whose_stored_cards_is_not_a_table_is_refused(self):
        copier = _copier(
            {
                "1": {"name": "One", "values": {"a": 1}},
                "2": {"name": "Two", "values": {}, "cards": "junk"},
            }
        )

        with pytest.raises(ValueError):
            copier.copy(Scope("1"), Scope("2", "c"), "Two")

    def test_the_targets_other_level_and_unknown_keys_are_kept(self):
        copier = _copier(
            {
                "1": {"name": "One", "values": {"a": 1}},
                "2": {
                    "name": "Two",
                    "values": {"a": 5, "zz": 1},
                    "cards": {"c": {"values": {"b": 3}}},
                },
            }
        )

        stored = copier.copy(Scope("1"), Scope("2"), "Two")

        assert stored["2"]["values"] == {"a": 1, "zz": 1}
        assert stored["2"]["cards"] == {"c": {"values": {"b": 3}}}

    def test_replaces_says_whether_the_target_has_its_own(self):
        copier = _copier(
            {"1": {"name": "One", "values": {}}, "2": {"name": "Two", "values": {}}}
        )

        assert copier.replaces(Scope("2")) and not copier.replaces(Scope("3"))

    @pytest.mark.parametrize(
        "source, target", [(Scope("3"), Scope("2")), (Scope("1"), Scope("1"))]
    )
    def test_nothing_to_copy_or_onto_itself_is_refused(self, source, target):
        with pytest.raises(ValueError):
            _copier({"1": {"name": "One", "values": {"a": 1}}}).copy(
                source, target, "x"
            )


class TestMissingFields:
    def test_a_field_the_target_lacks_is_named(self):
        values = {"field": "Front", "many": "Back, Extra"}

        assert ScopeCopy.missing_fields(
            values, ["field", "many"], ["front", "Back"]
        ) == ["many"]

    def test_unknown_fields_flag_nothing(self):
        assert ScopeCopy.missing_fields({"field": "X"}, ["field"], []) == []


class TestTheSwitchIsNotCopied:
    def test_a_copy_neither_brings_the_sources_switch_nor_drops_the_targets(self):
        copier = _copier(
            {
                "1": {"name": "One", "values": {"a": 1}, "enabled": False},
                "2": {
                    "name": "Two",
                    "values": {"a": 5},
                    "cards": {"c": {"values": {"a": 6}, "enabled": True}},
                },
            }
        )

        onto_note_type = copier.copy(Scope("1"), Scope("2"), "Two")
        onto_card = copier.copy(Scope("1"), Scope("2", "c"), "Two")
        onto_new = copier.copy(Scope("1"), Scope("3"), "Three")

        assert "enabled" not in onto_note_type["2"]
        assert onto_note_type["2"]["values"] == {"a": 1}
        assert onto_card["2"]["cards"]["c"] == {"values": {"a": 1}, "enabled": True}
        assert onto_new["3"] == {"name": "Three", "values": {"a": 1}}
