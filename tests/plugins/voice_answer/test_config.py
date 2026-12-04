"""Voice Answer's settings form: the language dropdown, its groups and its dependent fields.

What the learner sees is decided by the model's declarations (``Field(choices=, section=,
requires=, step=)``) and drawn by the generic panel, so it is checked through the same path the
settings page takes: the plugin's schema, then the panel payload.
"""

from __future__ import annotations

from itertools import groupby

from omnia.core import i18n
from omnia.core.config.base import PersistedModel
from omnia.gui.settings.config_panel import panel_payload
from omnia.gui.settings.controls.note_type_map import NoteTypeMap
from omnia.plugins.voice_answer import VoiceAnswerPlugin
from omnia.plugins.voice_answer.config import VoiceAnswerSettings


def _rows(**values: object) -> dict[str, dict]:
    plugin = VoiceAnswerPlugin()
    payload = panel_payload(
        plugin_id=plugin.id,
        name=plugin.name,
        fields=plugin.config_schema(),
        values={**VoiceAnswerSettings().dict(), **values},
    )
    return {row["key"]: row for row in payload["fields"]}


class TestTheLanguageIsADropdown:
    def test_it_offers_detect_first_then_the_languages(self):
        row = _rows()["language"]

        assert row["control"] == "dropdown"
        assert row["choices"][0] == ""
        assert row["choiceLabels"][0] == "Detect automatically"
        assert row["choiceLabels"][row["choices"].index("en")] == "English"

    def test_the_stored_code_is_what_is_selected(self):
        assert _rows(language="vi")["language"]["value"] == "vi"

    def test_a_code_it_does_not_offer_is_kept_and_shown_as_itself(self):
        row = _rows(language="yue")["language"]

        assert row["value"] == "yue"
        assert row["choices"][-1] == "yue"
        assert row["choiceLabels"][-1] == "yue"

    def test_such_a_code_still_loads(self):
        # ADR-010: the dropdown is presentation; another build's value is never refused.
        assert VoiceAnswerSettings(language="yue").language == "yue"

    def test_the_names_follow_the_language(self):
        i18n.set_language("vi")

        row = _rows()["language"]

        assert row["choiceLabels"][0] == "Tự nhận ra"
        assert row["choiceLabels"][row["choices"].index("en")] == "Tiếng Anh"


class TestTheForm:
    def test_the_fields_are_grouped_in_order(self):
        sections = [row["section"] for row in _rows().values()]

        assert [name for name, _ in groupby(sections)] == [
            "Recording",
            "Note types",
            "Checking",
            "Grading",
        ]

    def test_the_answer_fields_every_note_type_shared_are_off_the_form(self):
        assert not set(_rows()) & {"answer_fields", "key_phrases_field"}

    def test_each_dependent_field_names_its_switch(self):
        rows = _rows()

        assert {
            key: row["requires"] for key, row in rows.items() if "requires" in row
        } == {
            "position": "show_button",
            "semantic_threshold": "semantic_check",
            "good_from": "grade_from_coverage",
            "hard_from": "grade_from_coverage",
        }

    def test_the_top_of_the_meaning_scale_is_on_the_grid(self):
        # Tenths stop at 0.9 on a 0.3–0.95 scale; twentieths land on 0.95 exactly.
        row = _rows()["semantic_threshold"]

        assert row["step"] == 0.05
        assert round(row["max"] / row["step"], 9) == 19


class TestTheNoteTypeMap:
    def test_it_opens_the_note_types_group_with_the_default_language_under_it(self):
        rows = _rows()
        keys = list(rows)

        assert rows["note_types"]["control"] == "note_type_map"
        assert rows["note_types"]["section"] == "Note types"
        assert keys.index("language") == keys.index("note_types") + 1
        assert rows["language"]["label"] == "Default language"

    def test_an_entry_picks_its_fields_and_its_language(self):
        entry = {f.key: f for f in VoiceAnswerPlugin().config_schema()}["note_types"]

        assert [(f.key, f.kind) for f in entry.entry_fields] == [
            ("answer_fields", "note_fields"),
            ("key_phrases_field", "note_field"),
            ("language", "choice"),
        ]

    def test_an_entrys_blanks_say_what_they_mean(self):
        entry = {f.key: f for f in VoiceAnswerPlugin().config_schema()}["note_types"]
        fields = {f.key: f for f in entry.entry_fields}

        assert fields["answer_fields"].blank_label == "Detect from the card"
        assert fields["key_phrases_field"].blank_label == "(none)"
        assert fields["language"].choice_labels[""] == "Default language"

    def test_an_entry_it_cannot_read_does_not_refuse_the_section(self):
        # The map was once typed with its entry model, so one entry in another shape made the
        # WHOLE section fail, and Voice Answer then never switched on (ADR-010).
        settings = VoiceAnswerSettings.parse_obj(
            {
                "note_types": {
                    "Odd": "x",
                    "Listy": ["Back"],
                    "IV": {"answer_fields": "Say"},
                }
            }
        )

        assert settings.note_types["Odd"] == "x"


class _OldNoteTypeFields(PersistedModel):
    """A frozen copy of the entry model every earlier build reads entries with."""

    answer_fields: str = "Back, Say"
    key_phrases_field: str = "KeyPhrases"


class _OldSettings(PersistedModel):
    """The map as earlier builds type it: every entry parsed as the frozen copy above."""

    note_types: dict[str, _OldNoteTypeFields] = {}


class TestWhatAnOlderBuildReads:
    """Entries written through the map must parse on a device that has not upgraded."""

    def test_every_entry_the_map_writes_parses_with_the_old_entry_model(self):
        field = {f.key: f for f in VoiceAnswerPlugin().config_schema()}["note_types"]
        written = NoteTypeMap(field).merged(
            {},
            {
                "entries": {
                    "Basic": {"answer_fields": "Back", "key_phrases_field": ""},
                    "Cloze": {"answer_fields": "", "language": "fr"},
                    "IV": {"answer_fields": "Back, Say", "language": ""},
                }
            },
        )

        old = _OldSettings.parse_obj({"note_types": written})

        assert old.note_types["Basic"].answer_fields == "Back"
        assert old.note_types["Basic"].key_phrases_field == ""
        assert old.note_types["IV"].answer_fields == "Back, Say"

    def test_a_blank_answer_is_left_out_so_an_older_build_reads_its_own_default(self):
        field = {f.key: f for f in VoiceAnswerPlugin().config_schema()}["note_types"]
        written = NoteTypeMap(field).merged(
            {}, {"entries": {"Cloze": {"answer_fields": "", "language": ""}}}
        )

        assert written == {"Cloze": {}}
        assert (
            _OldSettings.parse_obj({"note_types": written})
            .note_types["Cloze"]
            .answer_fields
            == "Back, Say"
        )
