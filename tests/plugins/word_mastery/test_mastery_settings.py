"""Word-mastery settings: ADR-010 round trips, the note-type map, template roles."""

from __future__ import annotations

from omnia.plugins.word_mastery import WordMasteryPlugin
from omnia.plugins.word_mastery.config import (
    NoteTypeMap,
    TemplateRole,
    WordMasterySettings,
)
from omnia.plugins.word_mastery.logic import NoteTypeRoles


class TestSettingsRoundTrip:
    def test_every_field_has_a_default(self):
        settings = WordMasterySettings.parse_obj({})
        assert settings.note_types == {}
        assert settings.unlock_stability_days == 21.0
        assert settings.daily_unlock_cap == 10
        assert settings.expose_to_templates is True
        assert settings.release_to_front is True

    def test_unknown_keys_survive_a_round_trip(self):
        # A newer Omnia on another device wrote keys this build does not know (ADR-010).
        stored = {
            "hold_below": 0.7,
            "from_the_future": {"x": 1},
            "note_types": {"Vocab": {"enabled": True, "new_key": [1, 2]}},
        }

        dumped = WordMasterySettings.parse_obj(stored).dict()

        assert dumped["from_the_future"] == {"x": 1}
        assert dumped["note_types"]["Vocab"]["new_key"] == [1, 2]
        assert dumped["hold_below"] == 0.7

    def test_a_malformed_note_type_entry_does_not_break_the_section(self):
        settings = WordMasterySettings.parse_obj({"note_types": {"Vocab": "oops"}})
        assert settings.note_type_map().enabled_roles() == {}

    def test_the_schema_offers_the_flat_options_only(self):
        keys = {field.key for field in WordMasteryPlugin().config_schema()}
        assert "hold_below" in keys
        assert "note_types" not in keys
        assert "unlock_counter" not in keys
        assert "release_to_front" in keys
        assert "front_catch_up" not in keys


class TestNoteTypeMap:
    def test_reads_enabled_entries_leniently(self):
        mapping = NoteTypeMap(
            {
                "Vocab": {
                    "core_templates": ["A", 3, ""],
                    "relation_templates": ["Syn"],
                    "truth_templates": ["A"],
                },
                "Off": {"enabled": False, "relation_templates": ["Syn"]},
                "Junk": ["not", "a", "table"],
            }
        )

        assert mapping.enabled_roles() == {
            "Vocab": NoteTypeRoles.of(core=["A"], relation=["Syn"], truth=["A"])
        }
        assert mapping.is_enabled("Off") is False
        # Absent lists stay "not configured" (None), not "configured: none".
        assert mapping.stored_roles("Off") == NoteTypeRoles.of(relation=["Syn"])
        assert mapping.stored_roles("Off").core_templates is None

    def test_an_explicit_empty_list_is_kept_apart_from_an_absent_one(self):
        roles = NoteTypeMap(
            {"Vocab": {"core_templates": [], "truth_templates": []}}
        ).roles("Vocab")

        assert roles is not None
        assert roles.core_templates == frozenset()
        assert roles.truth_templates == frozenset()

    def test_an_edit_keeps_every_other_entry_and_key(self):
        stored = {
            "Vocab": {"enabled": True, "relation_templates": ["Syn"], "extra": 1},
            "Other": {"enabled": True},
            "Junk": "kept",
        }

        edited = NoteTypeMap(stored).with_edit(
            "Vocab", enabled=False, core=["A"], relation=["Ant"], truth=[]
        )

        assert edited["Vocab"] == {
            "enabled": False,
            "relation_templates": ["Ant"],
            "core_templates": ["A"],
            "truth_templates": [],
            "extra": 1,
        }
        assert edited["Other"] == {"enabled": True}
        assert edited["Junk"] == "kept"
        assert stored["Vocab"]["relation_templates"] == ["Syn"]  # input untouched


class TestWithEnabled:
    def test_flips_only_the_flag(self):
        stored = {"Vocab": {"enabled": True, "relation_templates": ["Syn"], "x": 1}}

        edited = NoteTypeMap(stored).with_enabled("Vocab", False)

        assert edited == {
            "Vocab": {"enabled": False, "relation_templates": ["Syn"], "x": 1}
        }

    def test_a_malformed_entry_becomes_just_the_flag(self):
        assert NoteTypeMap({"Vocab": "junk"}).with_enabled("Vocab", True) == {
            "Vocab": {"enabled": True}
        }


class TestTemplateRole:
    def test_a_new_note_type_offers_the_typed_card_as_truth(self):
        assigned = TemplateRole.assign(
            ["Word->Mean", "Mean->Word"],
            NoteTypeRoles(),
            typed=["Mean->Word"],
            configured=False,
        )
        assert assigned == {
            "Word->Mean": TemplateRole.CORE,
            "Mean->Word": TemplateRole.TRUTH,
        }

    def test_a_configured_note_type_shows_its_roles_and_keeps_stale_names(self):
        roles = NoteTypeRoles.of(core=["A", "Gone"], relation=["Syn"], truth=["A"])

        assigned = TemplateRole.assign(["A", "B", "Syn"], roles)

        assert assigned == {
            "A": TemplateRole.TRUTH,
            "B": TemplateRole.UNUSED,
            "Syn": TemplateRole.RELATION,
            "Gone": TemplateRole.CORE,
        }

    def test_to_lists_counts_truth_as_core(self):
        lists = TemplateRole.to_lists(
            {
                "A": TemplateRole.TRUTH,
                "B": TemplateRole.CORE,
                "C": TemplateRole.RELATION,
                "D": TemplateRole.UNUSED,
            }
        )
        assert lists == {"core": ["A", "B"], "relation": ["C"], "truth": ["A"]}
