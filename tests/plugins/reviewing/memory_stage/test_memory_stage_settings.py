"""Memory Stages settings: ADR-010 round trips and the note-type map's merges (ADR-091)."""

from __future__ import annotations

from omnia.plugins.reviewing.memory_stage import MemoryStagePlugin
from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings, NoteTypeMap


class TestSettingsRoundTrip:
    def test_every_field_has_a_default(self):
        settings = MemoryStageSettings.parse_obj({})
        assert settings.note_types == {}
        assert settings.release_to_front is True
        assert settings.hold_below == 0.80
        assert settings.choice_spoken_penalty == 0.0

    def test_the_retired_slow_answer_key_is_dropped_on_load(self):
        # ADR-094: Memory Stages grades no quiz; the key is read away, never refused.
        loaded = MemoryStageSettings.parse_obj({"slow_answer_ms": 30_000})

        assert "slow_answer_ms" not in loaded.dict()

    def test_old_flat_keys_and_unknown_keys_survive_a_round_trip(self):
        # Keys this build no longer reads (the stages and formats) or does not know (ADR-010).
        stored = {
            "hold_below": 0.7,
            "cued_from": 0.75,
            "expose_to_templates": False,
            "from_the_future": {"x": 1},
            "note_types": {"Vocab": {"enabled": True, "new_key": [1, 2]}},
        }

        dumped = MemoryStageSettings.parse_obj(stored).dict()

        assert dumped["cued_from"] == 0.75 and dumped["expose_to_templates"] is False
        assert dumped["from_the_future"] == {"x": 1}
        assert dumped["note_types"]["Vocab"]["new_key"] == [1, 2]
        assert dumped["hold_below"] == 0.7

    def test_a_malformed_note_type_entry_does_not_break_the_section(self):
        settings = MemoryStageSettings.parse_obj({"note_types": {"Vocab": "oops"}})
        assert settings.note_type_map().setups(lambda n: [], lambda n: []) == {}

    def test_the_schema_offers_the_flat_options_only(self):
        keys = {field.key for field in MemoryStagePlugin().config_schema()}
        assert {"hold_below", "release_to_front", "choice_spoken_penalty"} <= keys
        assert "slow_answer_ms" not in keys
        assert not {"note_types", "unlock_counter", "front_catch_up"} & keys


class TestNoteTypeMap:
    def test_setups_of_the_enabled_entries(self):
        stored = {
            "Vocab": {"templates": {"Typed": {"answer_field": "Word"}}},
            "Off": {"enabled": False, "templates": {}},
            "Broken": "oops",
        }
        setups = NoteTypeMap(stored).setups(lambda n: ["Typed", "Other"], lambda n: [])
        assert list(setups) == ["Vocab"]
        assert setups["Vocab"].spec("Typed").asks
        assert not setups["Vocab"].spec("Other").asks

    def test_an_edit_merges_top_level_then_per_template_then_per_key(self):
        stored = {
            "Vocab": {
                "enabled": True,
                "choice_below": 0.7,
                "new_key": 1,
                "templates": {
                    "Typed": {"answer_field": "Word", "from_the_future": "x"},
                    "Renamed": {"answer_field": "Old"},
                },
            },
            "Other": {"enabled": False},
        }

        merged = NoteTypeMap(stored).with_note_type(
            "Vocab", {"choice_below": 0.6}, {"Typed": {"cue_style": "scramble"}}
        )

        assert merged["Other"] == {"enabled": False}
        entry = merged["Vocab"]
        assert entry["choice_below"] == 0.6 and entry["new_key"] == 1
        assert entry["templates"]["Typed"] == {
            "answer_field": "Word",
            "from_the_future": "x",
            "cue_style": "scramble",
        }
        assert entry["templates"]["Renamed"] == {"answer_field": "Old"}

    def test_a_malformed_template_table_is_replaced_only_when_edited(self):
        stored = {"Vocab": {"templates": {"Typed": "oops", "Other": "keep"}}}
        merged = NoteTypeMap(stored).with_note_type("Vocab", {}, {"Typed": {"a": 1}})
        assert merged["Vocab"]["templates"] == {"Typed": {"a": 1}, "Other": "keep"}

    def test_a_listed_note_type_switched_off_has_no_setup_but_keeps_it(self):
        stored = {
            "Vocab": {"running": False, "templates": {"Typed": {"answer_field": "W"}}},
            "Words": {"running": True, "templates": {}},
        }
        notes = NoteTypeMap(stored)

        setups = notes.setups(lambda n: ["Typed"], lambda n: [])

        assert list(setups) == ["Words"]
        assert notes.is_enabled("Vocab") and not notes.is_running("Vocab")
        assert notes.setup("Vocab", ["Typed"], []).spec("Typed").asks
        assert "switched off" in notes.summary("Vocab")

    def test_with_running_writes_only_false_and_on_drops_the_key(self):
        stored = {"Vocab": {"enabled": True, "templates": {"T": {}}}, "Bad": "x"}

        off = NoteTypeMap(stored).with_running("Vocab", False)
        on = NoteTypeMap(off).with_running("Vocab", True)

        assert off["Vocab"] == {
            "enabled": True,
            "running": False,
            "templates": {"T": {}},
        }
        assert on["Vocab"] == stored["Vocab"]
        # An entry that is not a table is listed by no page: left as stored.
        assert NoteTypeMap(stored).with_running("Bad", False)["Bad"] == "x"

    def test_with_enabled_flips_only_the_flag(self):
        stored = {"Vocab": {"enabled": True, "templates": {"T": {}}}, "Bad": "x"}
        assert NoteTypeMap(stored).with_enabled("Vocab", False)["Vocab"] == {
            "enabled": False,
            "templates": {"T": {}},
        }
        assert NoteTypeMap(stored).with_enabled("Bad", True)["Bad"] == {"enabled": True}


class TestItsNoteTypesPage:
    def test_it_keeps_its_note_types_on_its_own_page(self):
        # ADR-090: Memory Stages' own page lists its note types; its header has no button.
        assert MemoryStagePlugin.own_note_type_page is True
