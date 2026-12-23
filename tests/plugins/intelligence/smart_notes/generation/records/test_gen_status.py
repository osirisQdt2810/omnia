"""Tests for the generation-status verdict: tags, the opt-in status field, and its exclusions.

Pure logic, headless: a note here is a tiny fake with a ``tags`` list and dict-style fields,
which is all :class:`StatusRecorder` touches.
"""

from __future__ import annotations

from datetime import datetime

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine import BlockedField, FailedField
from omnia.plugins.intelligence.smart_notes.engine.dependencies.staleness import (
    FieldEdit,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    BLOCKED_TAG,
    FAILED_TAG,
    STATUS_FIELD,
    GenerationStatus,
    NoteMarks,
    StatusRecorder,
    is_status_field,
    judges_whole_note,
    note_types_needing_status_field,
    smart_field_names,
)

_WHEN = datetime(2026, 12, 2, 16, 40)


class _Note:
    def __init__(self, fields=None, tags=()):
        self._fields = dict(fields or {})
        self.tags = list(tags)

    def keys(self):
        return list(self._fields)

    def __contains__(self, key):
        return key in self._fields

    def __getitem__(self, key):
        return self._fields[key]

    def __setitem__(self, key, value):
        self._fields[key] = value


def _recorder(record_field=False):
    return StatusRecorder(record_field=record_field, clock=lambda: _WHEN)


class TestTheVerdict:
    def test_errored_and_blocked_fields_are_named(self):
        status = GenerationStatus.of(
            [BlockedField("Definition (cloze)", ["Definition"])],
            [FailedField("Image", "ai: HTTP 401", "error")],
        )

        assert status.failed_fields == ("Image",)
        assert status.blocked_fields == ("Definition (cloze)",)

    def test_an_unproductive_cloze_is_not_a_failure(self):
        status = GenerationStatus.of(
            [],
            [FailedField("Example (cloze)", "cloze: word not found", "unproductive")],
        )

        assert status == GenerationStatus()

    def test_describe_ok(self):
        assert GenerationStatus().describe(_WHEN) == "ok · 2026-12-02 16:40"

    def test_describe_failed_and_blocked(self):
        status = GenerationStatus(("Image", "Word (audio)"), ("Definition (cloze)",))

        assert status.describe(_WHEN) == (
            "failed: Image, Word (audio); blocked: Definition (cloze) · 2026-12-02 16:40"
        )

    def test_describe_whole_note_failure(self):
        assert GenerationStatus(broken=True).describe(_WHEN) == (
            "failed: whole note · 2026-12-02 16:40"
        )


class TestTagging:
    def test_failed_and_blocked_tags_are_added(self):
        note = _Note(tags=["vocab"])
        status = GenerationStatus(("Image",), ("Definition",))

        assert _recorder().apply(note, 1, status, attempted=True) is True
        assert note.tags == ["vocab", FAILED_TAG, BLOCKED_TAG]

    def test_a_clean_run_removes_both_tags(self):
        note = _Note(tags=["vocab", FAILED_TAG, BLOCKED_TAG])

        assert _recorder().apply(note, 1, GenerationStatus(), attempted=True) is True
        assert note.tags == ["vocab"]

    def test_tags_are_compared_case_insensitively(self):
        note = _Note(tags=["Omnia::Gen::Failed"])

        changed = _recorder().apply(
            note, 1, GenerationStatus(("Image",)), attempted=True
        )

        assert changed is False
        assert note.tags == ["Omnia::Gen::Failed"]

    def test_a_whole_note_failure_leaves_the_blocked_tag_alone(self):
        note = _Note(tags=[BLOCKED_TAG])

        _recorder().apply(note, 1, GenerationStatus(broken=True), attempted=True)

        assert sorted(note.tags) == sorted([BLOCKED_TAG, FAILED_TAG])

    def test_matching_tags_need_no_write(self):
        recorder = _recorder()

        assert not recorder.needs_write(
            GenerationStatus(("Image",)), NoteMarks((FAILED_TAG,)), attempted=True
        )
        assert not recorder.needs_write(
            GenerationStatus(), NoteMarks(("vocab",)), attempted=True
        )
        assert recorder.needs_write(
            GenerationStatus(), NoteMarks((BLOCKED_TAG,)), attempted=True
        )


class TestAPartialRunOnlyAddsTags:
    """A run that did not judge the whole note knows nothing about the fields it skipped."""

    def test_a_clean_partial_run_clears_nothing(self):
        note = _Note(tags=[FAILED_TAG, BLOCKED_TAG])

        changed = _recorder().apply(
            note, 1, GenerationStatus(complete=False), attempted=True
        )

        assert changed is False
        assert note.tags == [FAILED_TAG, BLOCKED_TAG]

    def test_a_partial_run_still_adds_what_it_found(self):
        note = _Note()

        _recorder().apply(
            note, 1, GenerationStatus(("Image",), complete=False), attempted=True
        )

        assert note.tags == [FAILED_TAG]

    def test_its_status_line_says_partial(self):
        status = GenerationStatus(blocked_fields=("Definition",), complete=False)

        assert status.describe(_WHEN) == (
            "partial: blocked: Definition · 2026-12-02 16:40"
        )

    def _config(self):
        return SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[
                SmartNotesFieldConfig(field="Definition", enabled=True),
                SmartNotesFieldConfig(field="Image", enabled=True),
            ],
        )

    def test_an_empty_unattempted_field_makes_a_run_partial(self):
        fields = {"Word": "cat", "Definition": "", "Image": ""}

        assert not judges_whole_note(self._config(), ["Definition"], fields)

    def test_a_filled_unattempted_field_does_not(self):
        fields = {"Word": "cat", "Definition": "a feline", "Image": ""}

        assert judges_whole_note(self._config(), ["image"], fields)

    def test_an_empty_field_the_note_is_not_meant_for_does_not(self):
        config = self._config()
        config.fields[1] = config.fields[1].copy(update={"applies_when": "Picture?"})
        fields = {"Word": "cat", "Definition": "", "Image": "", "Picture?": ""}

        # Image is not this note's row, so a run of Definition alone judged all there is.
        assert judges_whole_note(config, ["Definition"], fields)
        assert not judges_whole_note(
            config, ["Definition"], {**fields, "Picture?": "y"}
        )


class TestTheStatusField:
    def test_option_off_writes_no_field(self):
        note = _Note({STATUS_FIELD: ""})

        changed = _recorder(False).apply(
            note, 1, GenerationStatus(("Image",)), attempted=True
        )

        assert note[STATUS_FIELD] == ""
        assert changed is True  # the tag still changed

    def test_option_on_writes_the_verdict(self):
        note = _Note({STATUS_FIELD: ""})

        assert _recorder(True).apply(note, 1, GenerationStatus(), attempted=True)
        assert note[STATUS_FIELD] == "ok · 2026-12-02 16:40"

    def test_a_note_without_the_field_is_skipped_silently(self):
        note = _Note({"Word": "cat"})

        changed = _recorder(True).apply(note, 1, GenerationStatus(), attempted=True)

        assert changed is False
        assert "Word" in note and STATUS_FIELD not in note

    def test_a_skipped_note_keeps_its_field(self):
        note = _Note({STATUS_FIELD: "ok · earlier"})

        _recorder(True).apply(note, 1, GenerationStatus(), attempted=False)

        assert note[STATUS_FIELD] == "ok · earlier"

    def test_the_field_is_found_whatever_its_case(self):
        note = _Note({"omnia (GEN status)": ""})

        _recorder(True).apply(note, 1, GenerationStatus(), attempted=True)

        assert note["omnia (GEN status)"] == "ok · 2026-12-02 16:40"

    def test_an_attempted_note_needs_a_write_only_if_it_has_the_field(self):
        has = NoteMarks.read(_Note({STATUS_FIELD: ""}))
        lacks = NoteMarks.read(_Note({"Word": "cat"}))

        assert _recorder(True).needs_write(GenerationStatus(), has, attempted=True)
        assert not _recorder(True).needs_write(GenerationStatus(), has, attempted=False)
        assert not _recorder(True).needs_write(
            GenerationStatus(), lacks, attempted=True
        )


class TestTheStatusFieldIsNeverGenerationMaterial:
    def test_it_is_recognised_case_insensitively(self):
        assert is_status_field(" omnia (GEN status) ")
        assert not is_status_field("Definition")

    def test_it_is_never_a_generation_target(self):
        config = SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[
                SmartNotesFieldConfig(field=STATUS_FIELD, enabled=True, prompt="x"),
                SmartNotesFieldConfig(field="Definition", enabled=True, prompt="x"),
            ],
        )

        assert [f.field for f in config.generatable_fields()] == ["Definition"]

    def test_it_is_left_out_of_the_field_lists(self):
        assert smart_field_names(["Word", STATUS_FIELD.lower(), "Definition"]) == [
            "Word",
            "Definition",
        ]

    def test_a_prompt_reads_it_as_empty(self):
        from omnia.plugins.intelligence.smart_notes.engine import interpolate

        rendered = interpolate(
            "{{Word}} [{{Omnia (gen status)}}]",
            {"Word": "cat", STATUS_FIELD: "failed: Image · 2026-12-02 16:40"},
        )

        assert rendered == "cat []"

    def test_rewriting_it_is_not_a_review_edit(self):
        edit = FieldEdit.between(
            1,
            {STATUS_FIELD: "ok · a", "Word": "cat"},
            {STATUS_FIELD: "ok · b", "Word": "cat"},
        )

        assert not edit


class TestWhichNoteTypesNeedTheField:
    def _settings(self):
        row = SmartNotesFieldConfig(field="Definition", enabled=True)
        return SmartNotesSettings(
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Vocab", base_field="W", fields=[row]
                ),
                SmartNotesNoteTypeConfig(note_type="Has", base_field="W", fields=[row]),
                SmartNotesNoteTypeConfig(
                    note_type="Gone", base_field="W", fields=[row]
                ),
                SmartNotesNoteTypeConfig(note_type="Bare", base_field="W"),
            ]
        )

    def test_the_question_can_be_narrowed_to_one_note_type(self):
        needing = note_types_needing_status_field(
            self._settings(), lambda _name: ["W", "Definition"], only=["Has"]
        )

        assert needing == ["Has"]

    def test_only_existing_configured_note_types_lacking_it(self):
        fields = {
            "Vocab": ["W", "Definition"],
            "Has": ["W", "Definition", STATUS_FIELD.upper()],
            "Bare": ["W"],
        }

        needing = note_types_needing_status_field(
            self._settings(), lambda name: fields.get(name, [])
        )

        assert needing == ["Vocab"]
