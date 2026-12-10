"""What Memory Stages tells the Assistant about a note type: set up or not, and how."""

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
    def test_a_set_up_note_type_lists_its_asking_templates_and_its_chain(self):
        entry = {
            "templates": {
                "mean2word": {"answer_field": "Word", "unlocks_after": "word2mean"},
                "word2mean": {
                    "back_audio_swaps": [{"from": "Definition", "to": "Example 1"}]
                },
            }
        }

        line = _describe({"Vocab": entry})

        assert line == (
            'set up for this note type: card templates asking for an answer "mean2word"; '
            'unlock chain "mean2word" after "word2mean"'
        )

    def test_nothing_set_reads_as_none(self):
        line = _describe({"Vocab": {}})
        assert "asking for an answer none" in line and "unlock chain none" in line

    def test_a_switched_off_or_missing_entry_is_not_set_up(self):
        assert _describe({"Vocab": {"enabled": False}}).startswith("not set up")
        assert _describe({}).startswith("not set up")

    def test_no_note_type_says_nothing(self):
        assert _describe({}, name="") == ""
