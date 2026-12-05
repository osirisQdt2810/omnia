"""What Memory Stages tells the Assistant about a note type: set up or not, and its roles."""

from __future__ import annotations

from omnia.core.plugin import FeatureTarget
from omnia.plugins.reviewing.word_mastery import WordMasteryPlugin


class _Repo:
    def __init__(self, note_types):
        self.note_types = note_types

    def raw_section(self, _name):
        return {"note_types": self.note_types}


def _describe(note_types, name="Vocab"):
    return WordMasteryPlugin().describe_target(
        _Repo(note_types), FeatureTarget(note_type=name)
    )


class TestANoteType:
    def test_a_set_up_note_type_lists_its_roles(self):
        entry = {
            "core_templates": ["Definition", "Spell"],
            "relation_templates": ["Synonym"],
            "truth_templates": ["Spell"],
        }

        line = _describe({"Vocab": entry})

        assert line == (
            'set up for this note type: core templates "Definition", "Spell"; relation '
            'templates "Synonym"; truth templates "Spell"'
        )

    def test_unset_lists_read_as_the_defaults(self):
        line = _describe({"Vocab": {}})

        assert "core templates every non-relation template" in line
        assert "relation templates none" in line
        assert "truth templates the typing templates" in line

    def test_a_switched_off_or_missing_entry_is_not_set_up(self):
        assert _describe({"Vocab": {"enabled": False}}).startswith("not set up")
        assert _describe({}).startswith("not set up")
