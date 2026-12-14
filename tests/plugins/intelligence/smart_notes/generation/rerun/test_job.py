"""A resumable job: its chunks, its crossing-off, its narrowed settings and its saved form."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.rerun import RerunJob


def _job(ids=(1, 2, 3, 2)):
    return RerunJob.new("learner", "Vocab", ["Synonyms", "antonyms"], ids)


class TestTheJob:
    def test_duplicates_are_dropped_and_the_order_kept(self):
        job = _job()

        assert job.remaining == (1, 2, 3)
        assert (job.total, job.done, job.finished) == (3, 0, False)

    def test_chunks_are_crossed_off_until_it_is_finished(self):
        job = _job()

        assert job.next_chunk(2) == [1, 2]
        job = job.without([1, 2])
        assert (job.remaining, job.done) == ((3,), 2)
        assert job.without([3]).finished


class TestTheNarrowedSettings:
    def test_only_its_note_type_and_its_fields_overwrite(self):
        settings = SmartNotesSettings(
            regenerate_when_batching=True,
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Vocab",
                    base_field="Word",
                    fields=[
                        SmartNotesFieldConfig(field="Synonyms"),
                        SmartNotesFieldConfig(field="Antonyms"),
                        SmartNotesFieldConfig(field="Pick"),
                    ],
                ),
                SmartNotesNoteTypeConfig(note_type="Other", base_field="Front"),
            ],
        )

        narrowed = _job().settings_for(settings)

        assert narrowed is not None
        assert narrowed.regenerate_when_batching is False
        assert [config.note_type for config in narrowed.note_types] == ["Vocab"]
        assert [
            (row.field, row.overwrite) for row in narrowed.note_types[0].fields
        ] == [
            ("Synonyms", True),
            ("Antonyms", True),
            ("Pick", False),
        ]
        assert settings.note_types[0].fields[0].overwrite is False  # not mutated

    def test_none_when_the_note_type_lost_its_config(self):
        assert _job().settings_for(SmartNotesSettings()) is None


class TestTheSavedForm:
    def test_round_trips(self):
        job = _job().without([1])

        assert RerunJob.from_dict(job.to_dict()) == job

    def test_a_damaged_file_is_no_job(self):
        assert RerunJob.from_dict({"profile": "x"}) is None
        assert RerunJob.from_dict(["not", "a", "job"]) is None
