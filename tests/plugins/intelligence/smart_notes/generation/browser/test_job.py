"""A resumable job: its chunks, its crossing-off, its narrowed settings and its saved form."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.browser import (
    NO_OVERWRITE,
    GenerateJob,
    default_overwrite,
)
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    ALWAYS,
    OURS_ONLY,
)


def _job(ids=(1, 2, 3, 2), overwrite=NO_OVERWRITE):
    return GenerateJob.new(
        "learner", ["Vocab"], ["Synonyms", "antonyms"], ids, overwrite
    )


def _settings(**options):
    return SmartNotesSettings(
        note_types=[
            SmartNotesNoteTypeConfig(
                note_type="Vocab",
                base_field="Word",
                fields=[
                    SmartNotesFieldConfig(field="Synonyms", enabled=True),
                    SmartNotesFieldConfig(field="Antonyms", enabled=True),
                    SmartNotesFieldConfig(field="Pick", enabled=True, overwrite=True),
                ],
            ),
            SmartNotesNoteTypeConfig(note_type="Other", base_field="Front"),
        ],
        **options,
    )


def _rows(narrowed, index=0):
    return [
        (row.field, row.enabled, row.overwrite)
        for row in narrowed.note_types[index].fields
    ]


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
    def test_no_overwrite_fills_empty_picked_fields_and_leaves_the_rest_alone(self):
        settings = _settings(regenerate_when_batching=True, overwrite_scope=OURS_ONLY)

        narrowed = _job().settings_for(settings)

        assert narrowed is not None
        assert narrowed.regenerate_when_batching is False
        assert [config.note_type for config in narrowed.note_types] == ["Vocab"]
        # Picked: made only where empty. Not picked: not made at all, whatever its switch.
        assert _rows(narrowed) == [
            ("Synonyms", True, False),
            ("Antonyms", True, False),
            ("Pick", False, True),
        ]
        # A follower remade because its source changed is still under the learner's scope.
        assert narrowed.overwrite_scope == OURS_ONLY
        assert settings.note_types[0].fields[2].enabled is True  # not mutated

    def test_an_overwrite_scope_overwrites_the_picked_fields_under_it(self):
        narrowed = _job(overwrite=ALWAYS).settings_for(
            _settings(overwrite_scope=OURS_ONLY)
        )

        assert narrowed is not None
        assert _rows(narrowed)[:2] == [
            ("Synonyms", True, True),
            ("Antonyms", True, True),
        ]
        assert narrowed.overwrite_scope == ALWAYS

    def test_an_unpicked_field_following_a_picked_one_is_kept_in_step(self):
        from omnia.plugins.intelligence.smart_notes.config import FieldDep

        settings = SmartNotesSettings(
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Vocab",
                    base_field="Word",
                    fields=[
                        SmartNotesFieldConfig(field="Synonyms", enabled=True),
                        SmartNotesFieldConfig(
                            field="Pick",
                            enabled=True,
                            overwrite=True,
                            depends_on=[FieldDep(field="Synonyms", recompute=True)],
                        ),
                        SmartNotesFieldConfig(
                            field="Pick audio",
                            enabled=True,
                            depends_on=[FieldDep(field="Pick", recompute=True)],
                        ),
                        SmartNotesFieldConfig(
                            field="Picture",
                            enabled=True,
                            depends_on=[FieldDep(field="Synonyms")],
                        ),
                    ],
                )
            ]
        )
        job = GenerateJob.new("learner", ["Vocab"], ["Synonyms"], [1], ALWAYS)

        narrowed = job.settings_for(settings)

        assert narrowed is not None
        assert _rows(narrowed) == [
            ("Synonyms", True, True),
            ("Pick", True, False),  # follows Synonyms: remade only when it changes
            ("Pick audio", True, False),  # follows Pick, which follows Synonyms
            ("Picture", False, False),  # reads Synonyms but does not follow it
        ]

    def test_every_note_type_of_the_job_is_kept(self):
        job = GenerateJob.new("learner", ["Vocab", "Other", "Gone"], ["Synonyms"], [1])

        narrowed = job.settings_for(_settings())

        assert narrowed is not None
        assert [config.note_type for config in narrowed.note_types] == [
            "Vocab",
            "Other",
        ]

    def test_none_when_every_note_type_lost_its_config(self):
        assert _job().settings_for(SmartNotesSettings()) is None


class TestTheDefaultChoice:
    def test_follows_regenerate_when_batching_then_its_scope(self):
        assert default_overwrite(_settings(regenerate_when_batching=False)) == (
            NO_OVERWRITE
        )
        assert (
            default_overwrite(
                _settings(regenerate_when_batching=True, overwrite_scope=OURS_ONLY)
            )
            == OURS_ONLY
        )


class TestTheSavedForm:
    def test_round_trips(self):
        job = _job(overwrite=OURS_ONLY).without([1])

        assert GenerateJob.from_dict(job.to_dict()) == job

    def test_a_damaged_file_is_no_job(self):
        assert GenerateJob.from_dict({"profile": "x"}) is None
        assert GenerateJob.from_dict(["not", "a", "job"]) is None


class TestAJobTheOldRegenerateSaved:
    """The old "Regenerate fields…" saved one note type and no overwrite choice."""

    _OLD = {
        "profile": "learner",
        "note_type": "Vocab",
        "fields": ["Synonyms"],
        "remaining": [7, 8, 9],
        "total": 10,
    }

    def test_is_read_with_its_progress(self):
        job = GenerateJob.from_dict(self._OLD)

        assert job is not None
        assert job.note_types == ("Vocab",)
        assert job.fields == ("Synonyms",)
        assert (job.remaining, job.total, job.done) == ((7, 8, 9), 10, 7)

    def test_runs_as_it_started_picked_overwrite_the_rest_keep_their_switch(self):
        job = GenerateJob.from_dict(self._OLD)
        assert job is not None

        narrowed = job.settings_for(_settings(overwrite_scope=OURS_ONLY))

        assert narrowed is not None
        assert narrowed.regenerate_when_batching is False
        assert _rows(narrowed) == [
            ("Synonyms", True, True),
            ("Antonyms", True, False),
            ("Pick", True, True),
        ]
        # The scope the settings name, as the old job read it.
        assert narrowed.overwrite_scope == OURS_ONLY
