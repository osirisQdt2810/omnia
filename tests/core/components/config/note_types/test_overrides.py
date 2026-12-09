"""The stored override map of a feature's section: read leniently, written by merging."""

from __future__ import annotations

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
            {"1": "junk", "2": {"name": "B", "values": [1]}, "3": {"name": 5}}
        )
        assert [e.note_type_id for e in overrides.entries()] == ["3"]
        assert overrides.values_for(1) == {} and overrides.values_for("2") == {}
        assert not overrides.has(1) and overrides.has(3)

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
