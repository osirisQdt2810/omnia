"""Word-mastery settings: ADR-010 round trips, the note-type map, template roles."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery import WordMasteryPlugin
from omnia.plugins.reviewing.word_mastery.config import (
    NoteTypeMap,
    OverlayEdit,
    TemplateRole,
    WordMasterySettings,
)
from omnia.plugins.reviewing.word_mastery.stages.formats import SupportedFormats
from omnia.plugins.reviewing.word_mastery.stages.roles import NoteTypeRoles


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


class TestFormats:
    """The optional per-note-type ``formats`` list (absent: all three — ADR-010)."""

    def test_absent_unreadable_and_set_lists(self):
        mapping = NoteTypeMap(
            {
                "Vocab": {"enabled": True},
                "Phrasal": {"enabled": True, "formats": ["cued", "produce"]},
                "Junk": "not a table",
            }
        )

        assert mapping.formats("Vocab") == SupportedFormats()
        assert mapping.formats("Junk") == SupportedFormats()
        assert mapping.formats("Missing") == SupportedFormats()
        assert mapping.formats("Phrasal").values() == ["cued", "produce"]

    def test_an_edit_without_formats_leaves_the_stored_list_alone(self):
        stored = {"Vocab": {"formats": ["produce"]}, "Plain": {}}
        mapping = NoteTypeMap(stored)

        kept = mapping.with_edit("Vocab", enabled=True, core=[], relation=[], truth=[])
        absent = mapping.with_edit(
            "Plain", enabled=True, core=[], relation=[], truth=[]
        )

        assert kept["Vocab"]["formats"] == ["produce"]
        assert "formats" not in absent["Plain"]

    def test_an_edit_keeps_a_format_this_version_does_not_know(self):
        stored = {"Vocab": {"formats": ["choice", "speak"]}}

        edited = NoteTypeMap(stored).with_edit(
            "Vocab",
            enabled=True,
            core=[],
            relation=[],
            truth=[],
            formats=["cued", "produce"],
        )

        assert edited["Vocab"]["formats"] == ["cued", "produce", "speak"]
        assert NoteTypeMap(edited).formats("Vocab").values() == ["cued", "produce"]

    def test_the_settings_model_keeps_the_list(self):
        stored = {"note_types": {"Vocab": {"formats": ["cued"]}}}

        dumped = WordMasterySettings.parse_obj(stored).dict()

        assert dumped["note_types"]["Vocab"]["formats"] == ["cued"]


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


class TestOverlayKeys:
    """The answer-overlay keys live in a note type's entry, all optional (ADR-010)."""

    _ENTRY = {
        "enabled": True,
        "core_templates": ["Typed"],
        "answer_field": "Phrasal",
        "cue_field": "Meaning (vi)",
        "choices_field": "Family",
        "overlay": False,
        "overlay_templates": {"Typed": True, "Listening": False},
        "overlay_from_the_future": {"x": 1},
    }

    def test_the_keys_round_trip_through_the_settings_model(self):
        stored = {"note_types": {"Phrasal Verbs": dict(self._ENTRY)}}
        dumped = WordMasterySettings.parse_obj(stored).dict()
        assert dumped["note_types"]["Phrasal Verbs"] == self._ENTRY

    def test_they_are_read_back_as_the_overlay_settings(self):
        spec = NoteTypeMap({"P": self._ENTRY}).overlay("P")
        assert (spec.answer_field, spec.cue_field, spec.choices_field) == (
            "Phrasal",
            "Meaning (vi)",
            "Family",
        )
        assert spec.switched_on is False
        assert dict(spec.templates) == {"Typed": True, "Listening": False}

    def test_an_entry_without_them_has_no_overlay(self):
        spec = NoteTypeMap({"P": {"enabled": True}}).overlay("P")
        assert not spec.active and spec.answer_field == ""
        assert NoteTypeMap({}).overlay("absent") == spec

    def test_an_overlay_edit_merges_onto_the_entry(self):
        stored = {"P": dict(self._ENTRY), "Other": {"enabled": False, "k": 1}}
        edited = NoteTypeMap(stored).with_overlay(
            "P",
            {
                "cue_field": "",
                "overlay": True,
                "overlay_templates": {"Listening": True},
            },
        )
        assert edited["Other"] == {"enabled": False, "k": 1}
        entry = edited["P"]
        assert entry["cue_field"] == "" and entry["overlay"] is True
        assert entry["overlay_templates"] == {"Typed": True, "Listening": True}
        assert entry["answer_field"] == "Phrasal"
        assert entry["overlay_from_the_future"] == {"x": 1}
        assert stored["P"]["overlay"] is False  # the input is not mutated

    def test_a_roles_edit_keeps_the_overlay_keys(self):
        edited = NoteTypeMap({"P": dict(self._ENTRY)}).with_edit(
            "P", enabled=True, core=["Typed"], relation=[], truth=["Typed"]
        )
        assert edited["P"]["answer_field"] == "Phrasal"
        assert edited["P"]["overlay_templates"] == self._ENTRY["overlay_templates"]


class TestOverlayEdit:
    """What the dialog saves of an overlay edit: only what changed, merged (ADR-010)."""

    _STORED = {
        "P": {
            "enabled": True,
            "answer_field": "Phrasal",
            "overlay_templates": {"Typed": True},
            "k": 1,
        }
    }

    def test_nothing_changed_writes_nothing(self):
        current = NoteTypeMap(self._STORED)
        assert OverlayEdit().is_empty
        assert OverlayEdit().merge_onto(current, "P", enabled=True) is current

    def test_changed_keys_and_clicked_switches_are_merged(self):
        edit = OverlayEdit({"cue_field": "Meaning"}, {"Listening": False})
        merged = edit.merge_onto(NoteTypeMap(self._STORED), "P", enabled=True).raw()
        assert merged["P"] == {
            "enabled": True,
            "answer_field": "Phrasal",
            "cue_field": "Meaning",
            "overlay_templates": {"Typed": True, "Listening": False},
            "k": 1,
        }

    def test_a_new_entry_carries_the_choice_to_manage_it(self):
        # An entry without ``enabled`` reads as enabled: a note type not chosen must say so.
        edit = OverlayEdit({"answer_field": "Word"})
        merged = edit.merge_onto(NoteTypeMap({}), "New", enabled=False).raw()
        assert merged == {"New": {"answer_field": "Word", "enabled": False}}
        assert not NoteTypeMap(merged).is_enabled("New")

    def test_an_existing_entry_keeps_its_own_flag(self):
        edit = OverlayEdit({"overlay": False})
        merged = edit.merge_onto(NoteTypeMap(self._STORED), "P", enabled=False).raw()
        assert merged["P"]["enabled"] is True and merged["P"]["overlay"] is False

    def test_an_answer_mode_this_version_does_not_know_survives_an_edit(self):
        stored = {"P": {**self._STORED["P"], "answer_mode": "sing"}}
        edit = OverlayEdit({"group_field": "Section", "distinct_field": "Topic"})
        merged = edit.merge_onto(NoteTypeMap(stored), "P", enabled=True).raw()
        assert merged["P"]["answer_mode"] == "sing"
        assert merged["P"]["group_field"] == "Section"
        assert NoteTypeMap(merged).overlay("P").answer_mode == "type"
