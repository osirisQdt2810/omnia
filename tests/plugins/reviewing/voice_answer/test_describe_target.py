"""What Voice Answer tells the Assistant about a note type: the generic note-type map reading."""

from __future__ import annotations

from omnia.core.plugin import FeatureTarget
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin


class _Repo:
    def __init__(self, section):
        self.section = section

    def raw_section(self, _name):
        return dict(self.section)


class TestANoteType:
    def test_its_own_entry_with_the_fields_it_reads(self):
        repo = _Repo(
            {
                "note_types": {
                    "Interview": {
                        "answer_fields": "Answer",
                        "key_phrases_field": "KeyPhrases",
                        "prompt_secret": "never repeated",
                    }
                }
            }
        )

        line = VoiceAnswerPlugin().describe_target(
            repo, FeatureTarget(note_type="Interview")
        )

        assert line.startswith("note_types: its own entry for this note type (")
        assert "answer_fields=Answer" in line and "key_phrases_field=KeyPhrases" in line
        assert "never repeated" not in line

    def test_no_entry_says_so(self):
        line = VoiceAnswerPlugin().describe_target(
            _Repo({}), FeatureTarget(note_type="Basic")
        )

        assert line == "note_types: no entry for this note type (defaults apply)"

    def test_a_deck_gets_nothing(self):
        assert (
            VoiceAnswerPlugin().describe_target(_Repo({}), FeatureTarget(1, "D")) == ""
        )


class TestANoteTypesCards:
    def test_each_ticked_card_is_said_with_its_fields(self):
        repo = _Repo(
            {
                "note_types": {
                    "Vocab": {
                        "cards": {
                            "mean2word": {"key_phrases_field": "Word", "stem": False}
                        }
                    }
                }
            }
        )

        line = VoiceAnswerPlugin().describe_target(
            repo, FeatureTarget(note_type="Vocab")
        )

        assert line == (
            "note_types: its own entry for this note type "
            "(card mean2word: key_phrases_field=Word, stem=False)"
        )

    def test_no_card_ticked_says_so(self):
        repo = _Repo({"note_types": {"Vocab": {"cards": {}}}})

        line = VoiceAnswerPlugin().describe_target(
            repo, FeatureTarget(note_type="Vocab")
        )

        assert line.endswith("(no card ticked)")
