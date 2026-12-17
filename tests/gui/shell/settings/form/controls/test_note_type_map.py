"""A setting kept per note type: the rows the page draws, and how a save lands (pure).

The merge is the half that matters most. The table is synced, and a page that rebuilt it from
what it drew would delete every note type it did not draw, and every key of an entry this build
does not know (CONVENTIONS, "Config schema"; ADR-010).
"""

from __future__ import annotations

from omnia.core.components.config.fields import ConfigField
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.gui.shell.settings.form.controls.note_type_map import NoteTypeMap

_ENTRY = (
    ConfigField("answer_fields", "Answer", "note_fields", default="Back, Say"),
    ConfigField("key_phrases_field", "Phrases", "note_field", default="KeyPhrases"),
    ConfigField("language", "Language", "choice", default="", choices=("", "en")),
)
_MAP = ConfigField("note_types", "Note types", "note_type_map", entry_fields=_ENTRY)
_CHOICES = CollectionChoices(
    note_types=("Basic", "Cloze", "Interview"),
    fields_by_note_type={
        "Basic": ("Front", "Back"),
        "Cloze": ("Text", "Back Extra"),
        "Interview": ("Prompt", "Back", "Say", "KeyPhrases"),
    },
)


def _form(values, note_fields):
    """Stands in for the panel's entry form: what each row was given."""
    return [{"values": dict(values), "noteFields": list(note_fields)}]


def _rows(stored, choices=_CHOICES):
    payload = NoteTypeMap(_MAP).payload(stored, choices, _form)
    return {row["name"]: row for row in payload["noteTypes"]}


class TestTheRows:
    def test_the_stored_note_types_come_first_then_the_collections_others(self):
        payload = NoteTypeMap(_MAP).payload({"Interview": {}}, _CHOICES, _form)

        assert [(row["name"], row["stored"]) for row in payload["noteTypes"]] == [
            ("Interview", True),
            ("Basic", False),
            ("Cloze", False),
        ]

    def test_a_stored_entry_shows_its_values_and_the_default_of_a_key_it_lacks(self):
        row = _rows({"Interview": {"answer_fields": "Say"}})["Interview"]

        assert row["fields"][0]["values"] == {
            "answer_fields": "Say",
            "key_phrases_field": "KeyPhrases",
            "language": "",
        }

    def test_each_entry_is_drawn_with_its_own_note_types_fields(self):
        rows = _rows({})

        assert rows["Cloze"]["fields"][0]["noteFields"] == ["Text", "Back Extra"]
        assert rows["Basic"]["fields"][0]["noteFields"] == ["Front", "Back"]

    def test_a_new_entry_starts_only_on_fields_its_note_type_has(self):
        rows = _rows({})

        assert rows["Basic"]["fields"][0]["values"]["answer_fields"] == "Back"
        assert rows["Basic"]["fields"][0]["values"]["key_phrases_field"] == ""
        assert rows["Cloze"]["fields"][0]["values"]["answer_fields"] == ""
        assert rows["Interview"]["fields"][0]["values"] == {
            "answer_fields": "Back, Say",
            "key_phrases_field": "KeyPhrases",
            "language": "",
        }

    def test_a_stored_note_type_the_collection_lacks_is_listed_and_marked(self):
        row = _rows({"Gone": {"answer_fields": "Back"}})["Gone"]

        assert (row["stored"], row["inCollection"]) == (True, False)
        assert row["fields"][0]["noteFields"] == []

    def test_an_entry_that_is_not_a_table_is_not_listed(self):
        rows = _rows({"Basic": "oops", "Cloze": ["x"]})

        assert rows["Basic"]["stored"] is False
        assert rows["Cloze"]["stored"] is False

    def test_without_the_collection_only_the_stored_ones_are_listed(self):
        rows = _rows({"Interview": {}}, choices=None)

        assert list(rows) == ["Interview"]
        assert rows["Interview"]["inCollection"] is False

    def test_anything_stored_that_is_not_a_table_lists_none(self):
        assert NoteTypeMap(_MAP).payload("nope", None, _form) == {"noteTypes": []}


class TestTheMerge:
    def test_a_note_type_the_page_did_not_send_is_kept(self):
        stored = {"Basic": {"answer_fields": "Back"}, "Cloze": "kept as it is"}

        merged = NoteTypeMap(_MAP).merged(stored, {"entries": {}, "removed": []})

        assert merged == stored

    def test_removing_one_never_stored_changes_nothing(self):
        stored = {"Basic": {"answer_fields": "Back"}}

        merged = NoteTypeMap(_MAP).merged(stored, {"entries": {}, "removed": ["Cloze"]})

        assert merged == stored

    def test_a_removed_one_is_deleted(self):
        stored = {"Basic": {"answer_fields": "Back"}, "Cloze": {}}

        merged = NoteTypeMap(_MAP).merged(stored, {"entries": {}, "removed": ["Basic"]})

        assert merged == {"Cloze": {}}

    def test_an_edit_lands_on_the_stored_entry_keeping_keys_it_does_not_draw(self):
        stored = {"Basic": {"answer_fields": "Back", "future_key": 7}}
        posted = {"entries": {"Basic": {"answer_fields": "Front"}}, "removed": []}

        merged = NoteTypeMap(_MAP).merged(stored, posted)

        assert merged == {"Basic": {"answer_fields": "Front", "future_key": 7}}

    def test_a_new_note_type_is_added(self):
        posted = {"entries": {"Cloze": {"answer_fields": "Text"}}}

        assert NoteTypeMap(_MAP).merged({}, posted) == {
            "Cloze": {"answer_fields": "Text"}
        }

    def test_a_blank_that_is_also_the_default_is_left_out(self):
        stored = {"Basic": {"language": "en"}}
        posted = {"entries": {"Basic": {"language": ""}}}

        assert NoteTypeMap(_MAP).merged(stored, posted) == {"Basic": {}}

    def test_a_blank_that_differs_from_the_default_is_a_choice_and_is_kept(self):
        posted = {"entries": {"Basic": {"key_phrases_field": "", "answer_fields": ""}}}

        assert NoteTypeMap(_MAP).merged({}, posted) == {
            "Basic": {"key_phrases_field": "", "answer_fields": ""}
        }

    def test_only_the_entrys_declared_keys_are_written(self):
        posted = {"entries": {"Basic": {"answer_fields": "Back", "injected": "x"}}}

        assert NoteTypeMap(_MAP).merged({}, posted) == {
            "Basic": {"answer_fields": "Back"}
        }

    def test_an_entry_that_was_not_a_table_is_replaced_when_it_is_edited(self):
        posted = {"entries": {"Basic": {"answer_fields": "Back"}}}

        assert NoteTypeMap(_MAP).merged({"Basic": "oops"}, posted) == {
            "Basic": {"answer_fields": "Back"}
        }

    def test_a_malformed_post_changes_nothing(self):
        stored = {"Basic": {"answer_fields": "Back"}}

        for posted in (None, "x", ["Basic"], {"entries": "x", "removed": "Basic"}):
            assert NoteTypeMap(_MAP).merged(stored, posted) == stored

    def test_a_malformed_entry_or_name_is_skipped(self):
        posted = {"entries": {"": {"answer_fields": "x"}, "Basic": "x"}}

        assert NoteTypeMap(_MAP).merged({}, posted) == {}

    def test_what_was_stored_is_not_changed_in_place(self):
        stored = {"Basic": {"answer_fields": "Back"}}

        NoteTypeMap(_MAP).merged(stored, {"entries": {"Basic": {"answer_fields": "x"}}})

        assert stored == {"Basic": {"answer_fields": "Back"}}


class TestAPostedForm:
    def test_each_map_in_it_is_merged_onto_the_stored_section(self):
        stored_section = {"note_types": {"Basic": {"answer_fields": "Back"}}, "x": 1}
        values = {
            "x": 2,
            "note_types": {"entries": {"Cloze": {"answer_fields": "Text"}}},
        }

        merged = NoteTypeMap.merge_posted([_MAP], stored_section, values)

        assert merged == {
            "x": 2,
            "note_types": {
                "Basic": {"answer_fields": "Back"},
                "Cloze": {"answer_fields": "Text"},
            },
        }

    def test_a_form_that_did_not_send_the_map_leaves_it_out(self):
        merged = NoteTypeMap.merge_posted(
            [_MAP], {"note_types": {"Basic": {}}}, {"x": 1}
        )

        assert merged == {"x": 1}
