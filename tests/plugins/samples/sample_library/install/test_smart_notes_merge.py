"""Merging a sample's Smart Notes entry into ``omnia:smart_notes``.

The blob is synced and holds EVERY note type's setup, so the rules worth pinning are mostly
about what the merge leaves alone: other note types, global flags, the user's own rows, the
user's provider/model/voice on a replaced row, and keys this build does not know.
"""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.install.smart_notes_entry import (
    SMART_NOTES_CONFIG_KEY,
    TOOL_SLUG_RE,
    USER_TOOL_PREFIX,
    SmartNotesBlobError,
    SmartNotesEntryMerge,
    referenced_user_tools,
)
from tests.plugins.samples.sample_library.library_fakes import sample_rows

SAMPLE_ENTRY = {
    "note_type": "Vocab",
    "base_field": "Word",
    "decks": [12345],
    "fields": sample_rows(),
    "node_positions": {"Meaning": [1.0, 2.0], "Word (audio)": [3.0, 4.0]},
}


def _merge(stored, *, note_type="Vocab"):
    return SmartNotesEntryMerge(SAMPLE_ENTRY).merge(stored, note_type)


def _entry(blob, note_type="Vocab"):
    return next(e for e in blob["note_types"] if e["note_type"] == note_type)


def _rows(blob, note_type="Vocab"):
    return {r["field"]: r for r in _entry(blob, note_type)["fields"]}


class TestAFreshEntry:
    def test_no_blob_at_all_gets_the_samples_entry(self):
        result = _merge(None)

        assert result.created_entry
        assert result.added_rows == ("Meaning", "Word (audio)")
        assert _entry(result.blob)["base_field"] == "Word"

    def test_deck_ids_from_another_collection_are_dropped(self):
        # [] means "all decks"; a foreign id would restrict generation to an unrelated deck.
        assert _entry(_merge(None).blob)["decks"] == []

    def test_a_copy_gets_the_entry_under_its_own_name(self):
        result = _merge(None, note_type="Vocab (Omnia sample)")

        assert _entry(result.blob, "Vocab (Omnia sample)")["fields"]
        assert all(e["note_type"] != "Vocab" for e in result.blob["note_types"])

    def test_other_note_types_and_global_flags_are_untouched(self):
        stored = {
            "note_types": [{"note_type": "Other", "fields": [{"field": "X"}]}],
            "batch_notes_per_call": 3,
            "a_key_from_a_newer_omnia": {"kept": True},
        }

        blob = _merge(stored).blob

        assert blob["note_types"][0] == stored["note_types"][0]
        assert blob["batch_notes_per_call"] == 3
        assert blob["a_key_from_a_newer_omnia"] == {"kept": True}

    def test_the_stored_blob_is_not_mutated(self):
        stored = {"note_types": []}

        _merge(stored)

        assert stored == {"note_types": []}


class TestAnExistingEntry:
    def test_a_stale_entry_gets_the_samples_rows_but_keeps_the_users_provider(self):
        # A fresh install or a copy can find an entry left behind by a deleted note type of
        # the same name. The note type is the sample's now, so its rules must be too.
        mine = {
            "field": "Meaning",
            "type": "text",
            "prompt": "MY prompt",
            "provider": "x",
        }
        stored = {
            "note_types": [{"note_type": "Vocab", "base_field": "", "fields": [mine]}]
        }

        result = _merge(stored)
        rows = _rows(result.blob)

        assert not result.created_entry
        assert result.added_rows == ("Word (audio)",)
        assert result.replaced_rows == ("Meaning",)
        assert rows["Meaning"]["prompt"] == "Define {{Word}}"
        assert rows["Meaning"]["provider"] == "x"

    def test_an_empty_base_field_is_filled_but_a_chosen_one_is_kept(self):
        empty = {"note_types": [{"note_type": "Vocab", "fields": []}]}
        chosen = {
            "note_types": [{"note_type": "Vocab", "base_field": "Mine", "fields": []}]
        }

        assert _entry(_merge(empty).blob)["base_field"] == "Word"
        assert _entry(_merge(chosen).blob)["base_field"] == "Mine"

    def test_the_users_graph_layout_wins_over_the_samples(self):
        stored = {
            "note_types": [
                {
                    "note_type": "Vocab",
                    "fields": [],
                    "node_positions": {"Meaning": [9.0, 9.0]},
                }
            ]
        }

        layout = _entry(_merge(stored).blob)["node_positions"]

        assert layout == {"Meaning": [9.0, 9.0], "Word (audio)": [3.0, 4.0]}

    def test_the_users_deck_restriction_is_kept(self):
        stored = {"note_types": [{"note_type": "Vocab", "decks": [1], "fields": []}]}

        assert _entry(_merge(stored).blob)["decks"] == [1]


class TestUpdate:
    def _stored(self):
        return {
            "note_types": [
                {
                    "note_type": "Vocab",
                    "base_field": "Word",
                    "fields": [
                        {"field": "Own field", "prompt": "mine"},
                        {
                            "field": "Word (audio)",
                            "type": "tts",
                            "provider": "google_cloud",
                            "voice": "en-GB-Neural2-A",
                            "model": "m1",
                            "prompt": "old",
                            "future_option": 42,
                        },
                    ],
                }
            ]
        }

    def test_rows_of_the_samples_fields_are_replaced_in_place(self):
        result = _merge(self._stored())
        entry = _entry(result.blob)

        assert result.replaced_rows == ("Word (audio)",)
        assert result.added_rows == ("Meaning",)
        assert [r["field"] for r in entry["fields"]] == [
            "Own field",
            "Word (audio)",
            "Meaning",
        ]
        assert entry["fields"][1]["tools"] == [{"tool": "user:say-it", "params": {}}]
        assert (
            "prompt" not in sample_rows()[1]
        )  # nothing in the sample to overwrite with
        assert entry["fields"][1]["prompt"] == "old"

    def test_the_users_provider_model_and_voice_survive_a_replace(self):
        row = _rows(_merge(self._stored()).blob)["Word (audio)"]

        assert row["provider"] == "google_cloud"
        assert row["voice"] == "en-GB-Neural2-A"
        assert row["model"] == "m1"

    def test_a_key_only_a_newer_omnia_writes_survives_a_replace(self):
        row = _rows(_merge(self._stored()).blob)["Word (audio)"]

        assert row["future_option"] == 42

    def test_a_row_for_a_field_the_sample_does_not_know_is_kept(self):
        rows = _rows(_merge(self._stored()).blob)

        assert rows["Own field"] == {"field": "Own field", "prompt": "mine"}


class TestABlobThatCannotBeMergedInto:
    @pytest.mark.parametrize(
        "stored",
        [
            "text",
            ["a", "list"],
            {"note_types": "x"},
            {"note_types": [{"note_type": "Vocab", "fields": "x"}]},
        ],
    )
    def test_is_refused_rather_than_overwritten(self, stored):
        with pytest.raises(SmartNotesBlobError):
            _merge(stored)

    def test_an_entry_that_is_not_a_table_is_carried_through(self):
        stored = {"note_types": ["not an entry"]}

        blob = _merge(stored).blob

        assert blob["note_types"][0] == "not an entry"
        assert blob["note_types"][1]["note_type"] == "Vocab"


class TestReferencedUserTools:
    def test_lists_each_user_tool_once_and_skips_builtins_and_junk(self):
        entry = {
            "fields": [
                {"tools": [{"tool": "user:b"}, {"tool": "ai"}, {"tool": "user:a"}]},
                {"tools": [{"tool": "user:b"}, "junk"]},
                {"tools": None},
                "junk",
            ]
        }

        assert referenced_user_tools(entry) == ["a", "b"]


class TestTheRestatedSmartNotesContracts:
    """The library may not import Smart Notes (ADR-019), so it restates three of its
    contracts. Each is pinned to the original here, where importing both is allowed: a rename
    on either side fails this file instead of silently installing into a key nobody reads.
    """

    def test_the_config_key_is_the_one_smart_notes_reads(self):
        from omnia.plugins.intelligence.smart_notes.generation.records.store import (
            SmartNotesStore,
        )

        assert SMART_NOTES_CONFIG_KEY == SmartNotesStore.KEY

    def test_the_user_tool_prefix_is_smart_notes(self):
        from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import (
            USER_TOOL_PREFIX as SMART_NOTES_PREFIX,
        )

        assert USER_TOOL_PREFIX == SMART_NOTES_PREFIX

    def test_the_slug_rule_is_smart_notes(self):
        from omnia.plugins.intelligence.smart_notes.toolbox.user import naming

        assert TOOL_SLUG_RE.pattern == naming.SLUG_RE.pattern
