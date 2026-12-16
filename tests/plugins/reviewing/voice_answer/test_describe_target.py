"""What Voice Answer tells the Assistant about a note type: its scopes' own settings."""

from __future__ import annotations

from omnia.core.plugin import FeatureTarget
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from tests.plugins.reviewing.voice_answer.voice_fakes import scoped_section


class _Repo:
    def __init__(self, section):
        self.section = section

    def raw_section(self, _name):
        return dict(self.section)


def _line(section, note_type="Interview") -> str:
    plugin = VoiceAnswerPlugin()
    plugin.id = "voice_answer"
    return plugin.describe_target(_Repo(section), FeatureTarget(note_type=note_type))


class TestANoteType:
    def test_its_own_settings_with_the_picked_values(self):
        line = _line(
            scoped_section(
                {
                    "answer_fields": "Answer",
                    "key_phrases_field": "KeyPhrases",
                    "shortcut": "never repeated",
                }
            )
        )

        assert line.startswith("its own settings for the note type: ")
        assert "answer_fields=Answer" in line and "key_phrases_field=KeyPhrases" in line
        assert "never repeated" not in line

    def test_none_says_so(self):
        assert _line({}, "Basic") == (
            "no settings of its own for this note type (the global ones apply)"
        )

    def test_a_deck_gets_nothing(self):
        plugin = VoiceAnswerPlugin()
        assert plugin.describe_target(_Repo({}), FeatureTarget(1, "D")) == ""


class TestANoteTypesCards:
    def test_each_card_is_said_with_its_values(self):
        line = _line(
            scoped_section(
                {"answer_by_voice": False},
                {"mean2word": {"answer_by_voice": True, "key_phrases_field": "Word"}},
            )
        )

        assert line == (
            "its own settings for the note type: answer_by_voice=False; "
            "card mean2word: answer_by_voice=True, key_phrases_field=Word"
        )
