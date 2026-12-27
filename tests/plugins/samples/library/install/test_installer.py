"""Installing a sample's note type + Smart Notes entry into a (fake) collection.

Three cases, and one rule over all of them: an install never deletes a field, a card template
or a note. Fresh → create; name taken → update in place or install a copy; and in every case
the whole change is ONE undo step.
"""

from __future__ import annotations

import pytest

from omnia.core.language.notes import AudioTag
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from omnia.plugins.samples.library.install.installer import (
    InstallError,
    InstallMode,
    NoteTypeDiff,
    SampleInstaller,
)
from omnia.plugins.samples.library.install.retired_fields import (
    AudioCarry,
    FieldCarry,
    FieldRename,
)
from omnia.plugins.samples.library.install.smart_notes_entry import (
    SMART_NOTES_CONFIG_KEY,
)
from tests.plugins.samples.library.library_fakes import (
    FIELDS,
    FakeCollection,
    write_sample,
)


@pytest.fixture()
def sample(tmp_path):
    write_sample(tmp_path)
    return SampleCatalog(tmp_path).get("vocab")


@pytest.fixture()
def col():
    return FakeCollection()


def _install(col, sample, mode, **kwargs):
    installer = SampleInstaller(sample)
    plan = installer.plan(col, mode, **kwargs)
    return plan, installer.apply(col, plan)


class TestModes:
    def test_a_free_name_offers_only_create(self, col, sample):
        assert SampleInstaller(sample).modes(col) == (InstallMode.CREATE,)

    def test_a_taken_name_offers_update_or_copy(self, col, sample):
        col.models.add_existing("Vocab", ["Word"], ["Card 1"])

        assert SampleInstaller(sample).modes(col) == (
            InstallMode.UPDATE,
            InstallMode.COPY,
        )

    def test_a_placeholder_sample_cannot_be_installed(self, tmp_path):
        (tmp_path / "soon").mkdir()
        SampleDocument({"id": "soon", "title": "Soon", "version": "1"}).write(
            tmp_path / "soon" / DOCUMENT_FILE
        )
        placeholder = SampleCatalog(tmp_path).get("soon")

        with pytest.raises(InstallError, match="nothing to install"):
            SampleInstaller(placeholder)


class TestFreshInstall:
    def test_creates_the_note_type_exactly_as_the_sample_describes(self, col, sample):
        plan, _ = _install(col, sample, InstallMode.CREATE)
        model = col.models.by_name("Vocab")

        assert plan.target_name == "Vocab"
        assert [f["name"] for f in model["flds"]] == list(sample.note_type.fields)
        assert [(t["name"], t["qfmt"], t["afmt"]) for t in model["tmpls"]] == [
            ("Recognise", "{{Word}}", "{{Meaning}}"),
            ("Recall", "{{Meaning}}", "{{Word}}"),
        ]
        assert model["css"] == ".card { color: red; }"
        assert model["sortf"] == 0

    def test_the_smart_notes_entry_is_added(self, col, sample):
        _install(col, sample, InstallMode.CREATE)

        [entry] = col.config[SMART_NOTES_CONFIG_KEY]["note_types"]
        assert entry["note_type"] == "Vocab"
        assert [r["field"] for r in entry["fields"]] == ["Meaning", "Word (audio)"]

    def test_everything_is_one_undo_step(self, col, sample):
        _, changes = _install(col, sample, InstallMode.CREATE)

        assert changes == "merged-changes"
        assert col.log == [
            "undo_entry:Install sample: Vocab",
            "add_dict:Vocab",
            f"set_config:{SMART_NOTES_CONFIG_KEY}:undoable=True",
            "merge_undo:7",
        ]

    def test_create_over_a_taken_name_is_refused_at_planning(self, col, sample):
        col.models.add_existing("Vocab", ["Word"], ["Card 1"])

        with pytest.raises(InstallError, match="already exists"):
            SampleInstaller(sample).plan(col, InstallMode.CREATE)

    def test_a_name_taken_after_planning_is_refused_without_an_undo_step(
        self, col, sample
    ):
        installer = SampleInstaller(sample)
        plan = installer.plan(col, InstallMode.CREATE)
        col.models.add_existing("Vocab", ["Word"], ["Card 1"])

        with pytest.raises(InstallError, match="already exists"):
            installer.apply(col, plan)
        assert col.log == []  # no empty step left at the top of the undo history


class TestUpdate:
    @pytest.fixture()
    def existing(self, col):
        return col.models.add_existing(
            "Vocab",
            ["Word", "My own field", "Meaning"],
            ["Recognise", "My extra card"],
            css="old css",
        )

    def test_the_plan_says_what_changes_and_what_stays(self, col, sample, existing):
        plan = SampleInstaller(sample).plan(col, InstallMode.UPDATE)

        assert plan.diff == NoteTypeDiff(
            fields_to_add=("Example", "Word (audio)"),
            templates_to_add=("Recall",),
            templates_to_update=("Recognise",),
            templates_kept=("My extra card",),
            css_changes=True,
        )
        assert plan.diff.changes_schema
        text = "\n".join(plan.describe())
        assert "no field, card or note is deleted" in text
        assert "one-way (full) sync" in text

    def test_keeps_every_field_and_template_and_adds_the_missing_ones(
        self, col, sample, existing
    ):
        _install(col, sample, InstallMode.UPDATE)
        model = col.models.by_name("Vocab")

        assert [f["name"] for f in model["flds"]] == [
            "Word",
            "My own field",
            "Meaning",
            "Example",
            "Word (audio)",
        ]
        assert [t["name"] for t in model["tmpls"]] == [
            "Recognise",
            "My extra card",
            "Recall",
        ]

    def test_rewrites_the_shared_templates_and_the_css_only(
        self, col, sample, existing
    ):
        _install(col, sample, InstallMode.UPDATE)
        templates = {t["name"]: t for t in col.models.by_name("Vocab")["tmpls"]}

        assert templates["Recognise"]["qfmt"] == "{{Word}}"
        assert templates["My extra card"]["qfmt"] == "old My extra card front"
        assert col.models.by_name("Vocab")["css"] == ".card { color: red; }"

    def test_the_users_sort_field_is_kept(self, col, sample, existing):
        existing["sortf"] = 2
        col.models.update_dict(existing)

        _install(col, sample, InstallMode.UPDATE)

        assert col.models.by_name("Vocab")["sortf"] == 2

    def test_a_name_differing_only_in_case_is_refused(self, col, sample):
        # Anki would treat "word" as "Word"; Smart Notes rows and Memory Stages roles match
        # exactly, so an update would configure fields the note type does not have.
        col.models.add_existing("Vocab", ["word", "Meaning"], ["recognise"])

        with pytest.raises(InstallError, match="“word” \\(the sample says “Word”\\)"):
            SampleInstaller(sample).plan(col, InstallMode.UPDATE)

    def test_a_case_clash_made_after_planning_is_refused_at_apply(self, col, sample):
        col.models.add_existing("Vocab", ["Word"], ["Recognise"])
        installer = SampleInstaller(sample)
        plan = installer.plan(col, InstallMode.UPDATE)
        col.models.add_existing("Vocab", ["WORD"], ["Recognise"])

        with pytest.raises(InstallError, match="spells some names differently"):
            installer.apply(col, plan)
        assert col.log == []

    def test_the_css_replacement_is_always_stated(self, col, sample, existing):
        lines = SampleInstaller(sample).plan(col, InstallMode.UPDATE).describe()

        assert (
            "• replace the note type's styling (CSS); your current styling is not kept"
            in lines
        )

    def test_unchanged_css_is_not_mentioned(self, col, sample):
        col.models.add_existing(
            "Vocab", ["Word"], ["Recognise"], css=".card { color: red; }"
        )

        text = "\n".join(
            SampleInstaller(sample).plan(col, InstallMode.UPDATE).describe()
        )

        assert "styling" not in text

    def test_new_cards_for_existing_notes_are_announced(self, col, sample, existing):
        col.models.notes["Vocab"] = 5

        plan = SampleInstaller(sample).plan(col, InstallMode.UPDATE)

        assert plan.note_count == 5
        assert any(
            "Recall — this creates new cards for your 5 existing notes" in line
            for line in plan.describe()
        )

    def test_a_card_that_needs_a_new_field_is_not_announced_for_old_notes(
        self, col, tmp_path
    ):
        """None of them has it: neither a new card nor a gap on one."""
        col.models.add_existing("Vocab", ["Word"], ["Recognise"])
        col.models.notes["Vocab"] = 5
        write_sample(
            tmp_path,
            manifest={"memory_stage": {}, "recommended": []},
            note_type={
                "name": "Vocab",
                "css": "",
                "sort_field": "Word",
                "fields": [*FIELDS, "Title", "Ideas"],
                "templates": [
                    {"name": "Recognise", "front": "{{Word}}", "back": "{{Word}}"},
                    {
                        "name": "Lesson",
                        "front": "{{#Ideas}}{{Word}}{{Ideas}}{{/Ideas}}",
                        "back": "{{Title}}",
                    },
                ],
            },
        )

        plan = SampleInstaller(SampleCatalog(tmp_path).get("vocab")).plan(
            col, InstallMode.UPDATE
        )

        said = "\n".join(plan.describe())
        assert "Lesson — your 5 existing notes get no new card" in said
        assert "creates new cards" not in said and "empty" not in said

    def test_a_new_field_the_templates_render_is_warned_about(self, col, sample):
        col.models.add_existing("Vocab", ["Word"], ["Recognise", "Recall"])
        col.models.notes["Vocab"] = 3

        plan = SampleInstaller(sample).plan(col, InstallMode.UPDATE)

        assert plan.diff.blank_fields == ("Meaning",)  # rendered by both templates
        assert any(
            "your 3 existing notes have these new fields empty" in line
            and line.endswith(": Meaning")
            for line in plan.describe()
        )

    def test_an_update_asks_with_no_as_the_default(self, col, sample, existing):
        assert (
            not SampleInstaller(sample).plan(col, InstallMode.UPDATE).confirm_by_default
        )
        assert SampleInstaller(sample).plan(col, InstallMode.COPY).confirm_by_default

    def test_replaces_the_samples_rows_but_keeps_the_users_provider(
        self, col, sample, existing
    ):
        col.config[SMART_NOTES_CONFIG_KEY] = {
            "note_types": [
                {
                    "note_type": "Vocab",
                    "fields": [
                        {"field": "Word (audio)", "provider": "google_cloud"},
                        {"field": "My own field", "prompt": "mine"},
                    ],
                }
            ]
        }

        plan, _ = _install(col, sample, InstallMode.UPDATE)

        rows = {
            r["field"]: r
            for r in col.config[SMART_NOTES_CONFIG_KEY]["note_types"][0]["fields"]
        }
        assert plan.smart_notes.replaced_rows == ("Word (audio)",)
        assert rows["Word (audio)"]["provider"] == "google_cloud"
        assert rows["Word (audio)"]["tools"] == [{"tool": "user:say-it", "params": {}}]
        assert rows["My own field"] == {"field": "My own field", "prompt": "mine"}

    def test_the_voices_chosen_in_a_tools_options_outlive_an_update(
        self, col, sample, existing
    ):
        """A sample's audio tool names its provider and voices itself, not the row."""
        mine = {"provider": "custom:mine", "she": "a_voice", "speed": "fast"}
        rows = [
            {
                "field": "Word (audio)",
                "tools": [
                    {"tool": "user:say-it", "params": mine},
                    {"tool": "user:gone", "params": {"voice": "x"}},
                    "not a tool",
                ],
            }
        ]
        col.config[SMART_NOTES_CONFIG_KEY] = {
            "note_types": [{"note_type": "Vocab", "fields": rows}]
        }

        _install(col, sample, InstallMode.UPDATE)

        row, *_rest = col.config[SMART_NOTES_CONFIG_KEY]["note_types"][0]["fields"]
        # The options that are not a voice are the sample's to decide.
        assert row["tools"] == [
            {
                "tool": "user:say-it",
                "params": {"provider": "custom:mine", "she": "a_voice"},
            }
        ]

    def test_an_update_of_an_earlier_copy_targets_the_copy(self, col, sample):
        col.models.add_existing("Vocab (Omnia sample)", ["Word"], ["Recall"])

        plan, _ = _install(
            col, sample, InstallMode.UPDATE, target_name="Vocab (Omnia sample)"
        )

        assert plan.target_name == "Vocab (Omnia sample)"
        assert col.models.by_name("Vocab") is None

    def test_an_update_of_a_missing_note_type_is_refused(self, col, sample):
        with pytest.raises(InstallError, match="no note type called"):
            SampleInstaller(sample).plan(col, InstallMode.UPDATE)

    def test_a_smart_notes_blob_that_cannot_be_merged_stops_the_plan(
        self, col, sample, existing
    ):
        col.config[SMART_NOTES_CONFIG_KEY] = {"note_types": "corrupt"}

        with pytest.raises(InstallError, match="nothing was changed"):
            SampleInstaller(sample).plan(col, InstallMode.UPDATE)


class TestFieldRename:
    """A later version renamed ``Meaning (long)`` to ``Meaning``, replacing the short one."""

    @pytest.fixture()
    def renamed(self, tmp_path):
        write_sample(
            tmp_path,
            manifest={"field_renames": [{"from": "Meaning (long)", "to": "Meaning"}]},
        )
        return SampleCatalog(tmp_path).get("vocab")

    @pytest.fixture()
    def existing(self, col):
        model = col.models.add_existing(
            "Vocab", ["Word", "Meaning", "Meaning (long)"], ["Recognise"]
        )
        col.add_notes(
            model,
            {"Word": "a", "Meaning": "short a", "Meaning (long)": "long a"},
            {"Word": "b", "Meaning": "short b", "Meaning (long)": ""},
            {"Word": "c", "Meaning": "", "Meaning (long)": "<br>"},
            {"Word": "d", "Meaning": "short d", "Meaning (long)": " <div>&nbsp;</div>"},
        )
        return model

    def test_the_plan_removes_the_replaced_field_and_renames_the_other(
        self, col, renamed, existing
    ):
        plan = SampleInstaller(renamed).plan(col, InstallMode.UPDATE)

        assert plan.diff.fields_to_remove == ("Meaning",)
        assert plan.diff.fields_to_rename == (FieldRename("Meaning (long)", "Meaning"),)
        assert plan.diff.fields_to_carry == (FieldCarry("Meaning (long)", "Meaning"),)
        assert plan.diff.fields_to_add == ("Example", "Word (audio)")
        assert plan.diff.changes_schema
        text = "\n".join(plan.describe())
        assert "rename the field “Meaning (long)” to “Meaning”" in text
        assert (
            "a note whose “Meaning (long)” is empty keeps its “Meaning” content" in text
        )
        assert "no card or note is deleted" in text
        assert "choose Upload" in text

    def test_an_empty_renamed_field_takes_the_replaced_content_first(
        self, col, renamed, existing
    ):
        _install(col, renamed, InstallMode.UPDATE)

        long = {n["Word"]: n["Meaning (long)"] for n in col.notes.values()}
        assert long == {"a": "long a", "b": "short b", "c": "<br>", "d": "short d"}

    def test_content_then_remove_then_rename_in_one_undo_step(
        self, col, renamed, existing
    ):
        _install(col, renamed, InstallMode.UPDATE)

        assert col.log == [
            "undo_entry:Install sample: Vocab",
            "update_notes:[2, 4]",
            "update_dict:Vocab",  # the fields, saved before the templates are written
            "update_dict:Vocab",
            f"set_config:{SMART_NOTES_CONFIG_KEY}:undoable=True",
            "merge_undo:7",
        ]
        fields = col.models.by_name("Vocab")["flds"]
        assert [f["name"] for f in fields] == [
            "Word",
            "Meaning",
            "Example",
            "Word (audio)",
        ]
        assert (
            fields[1]["ord"] == 2
        )  # the long field itself, renamed: its content stays

    def test_the_templates_keep_every_reference_to_a_renamed_fields_new_name(
        self, col, existing, tmp_path
    ):
        # Anki strips a removed field's references from the templates on save; the new
        # templates name its successor ({{Meaning}} after the rename), so they come last.
        templates = [
            {
                "name": "Recognise",
                "front": "{{Word}}{{#Meaning}}<i>{{text:Meaning}}</i>{{/Meaning}}",
                "back": "{{FrontSide}}{{^Meaning}}none{{/Meaning}}{{Meaning}}",
            },
            {"name": "Recall", "front": "{{Meaning}}", "back": "{{Word}}"},
        ]
        write_sample(
            tmp_path,
            manifest={"field_renames": [{"from": "Meaning (long)", "to": "Meaning"}]},
            note_type={
                "name": "Vocab",
                "fields": ["Word", "Meaning", "Example", "Word (audio)"],
                "templates": templates,
                "css": ".card { color: red; }",
                "sort_field": "Word",
            },
        )

        _install(col, SampleCatalog(tmp_path).get("vocab"), InstallMode.UPDATE)

        stored = col.models.by_name("Vocab")["tmpls"]
        assert [(t["name"], t["qfmt"], t["afmt"]) for t in stored] == [
            (t["name"], t["front"], t["back"]) for t in templates
        ]

    def test_no_note_to_carry_writes_no_notes(self, col, renamed):
        model = col.models.add_existing(
            "Vocab", ["Word", "Meaning", "Meaning (long)"], ["Recognise"]
        )
        col.add_notes(model, {"Word": "a", "Meaning": "", "Meaning (long)": "long"})

        _install(col, renamed, InstallMode.UPDATE)

        assert not any(line.startswith("update_notes") for line in col.log)

    def test_a_note_type_without_the_old_field_is_not_renamed(self, col, renamed):
        col.models.add_existing("Vocab", ["Word", "Meaning"], ["Recognise"])

        plan = SampleInstaller(renamed).plan(col, InstallMode.UPDATE)

        assert plan.diff.fields_to_rename == ()
        assert plan.diff.fields_to_remove == ()

    def test_the_renamed_fields_smart_notes_row_is_dropped(
        self, col, renamed, existing
    ):
        col.config[SMART_NOTES_CONFIG_KEY] = {
            "note_types": [
                {
                    "note_type": "Vocab",
                    "fields": [{"field": "Meaning (long)", "prompt": "old"}],
                    "node_positions": {"Meaning (long)": [0, 0]},
                }
            ]
        }

        plan, _ = _install(col, renamed, InstallMode.UPDATE)

        entry = col.config[SMART_NOTES_CONFIG_KEY]["note_types"][0]
        assert plan.smart_notes.removed_rows == ("Meaning (long)",)
        assert [r["field"] for r in entry["fields"]] == ["Meaning", "Word (audio)"]
        assert "Meaning (long)" not in entry["node_positions"]
        assert "remove the rules of the renamed fields Meaning (long)" in "\n".join(
            plan.describe()
        )


class TestFieldRemoval:
    """A later version dropped ``Meaning (styled)`` (into ``Meaning``) and ``Old note``."""

    @pytest.fixture()
    def dropping(self, tmp_path):
        removals = [
            {"field": "Meaning (styled)", "into": "Meaning"},
            {"field": "Old note"},
        ]
        write_sample(tmp_path, manifest={"field_removals": removals})
        return SampleCatalog(tmp_path).get("vocab")

    @pytest.fixture()
    def existing(self, col):
        model = col.models.add_existing(
            "Vocab", ["Word", "Meaning", "Meaning (styled)", "Old note"], ["Recognise"]
        )
        col.add_notes(
            model,
            {"Word": "a", "Meaning": "x, y", "Meaning (styled)": "<b>x</b>, y"},
            {"Word": "b", "Meaning": "edited", "Meaning (styled)": "<b>stale</b>"},
            {"Word": "c", "Meaning": "", "Meaning (styled)": "<b>z</b>"},
        )
        for note in col.notes.values():
            note["Old note"] = "old"
        return model

    def test_the_plan_names_each_removal_and_where_its_content_goes(
        self, col, dropping, existing
    ):
        plan = SampleInstaller(dropping).plan(col, InstallMode.UPDATE)

        assert plan.diff.fields_to_remove == ("Meaning (styled)", "Old note")
        assert plan.diff.fields_to_carry == (FieldCarry("Meaning", "Meaning (styled)"),)
        text = "\n".join(plan.describe())
        assert (
            "remove the field “Meaning (styled)”; a note whose “Meaning” is empty or "
            "shows the same text takes its content first"
        ) in text
        assert "remove the field “Old note” and its content" in text

    def test_the_successor_takes_the_content_only_where_it_loses_nothing(
        self, col, dropping, existing
    ):
        _install(col, dropping, InstallMode.UPDATE)

        meaning = {n["Word"]: n["Meaning"] for n in col.notes.values()}
        assert meaning == {"a": "<b>x</b>, y", "b": "edited", "c": "<b>z</b>"}
        assert [f["name"] for f in col.models.by_name("Vocab")["flds"]] == [
            "Word",
            "Meaning",
            "Example",
            "Word (audio)",
        ]
        assert col.log[:3] == [
            "undo_entry:Install sample: Vocab",
            "update_notes:[1, 3]",
            "update_dict:Vocab",
        ]


def _audio_note(word: str, audio: str, filename: str) -> dict[str, str]:
    return {"Word": word, "Word (audio)": audio, "Word (audio filename)": filename}


class TestHtml5AudioRemoval:
    """ADR-102: ``Word (audio filename)`` retires; ``Word (audio)`` becomes ``<audio>``."""

    _TEMPLATES = [
        {
            "name": "Recognise",
            "front": '{{Word}}<span data-aud="word">{{Word (audio)}}</span>',
            "back": "{{#Word (audio)}}<button>▶</button>{{/Word (audio)}}{{Meaning}}",
        },
        {"name": "Recall", "front": "{{Meaning}}", "back": "{{Word}}"},
    ]

    @pytest.fixture()
    def audio_sample(self, tmp_path):
        removal = {
            "field": "Word (audio filename)",
            "into": "Word (audio)",
            "carry": "html5_audio",
        }
        write_sample(
            tmp_path,
            manifest={"field_removals": [removal]},
            note_type={
                "name": "Vocab",
                "fields": ["Word", "Meaning", "Example", "Word (audio)"],
                "templates": self._TEMPLATES,
                "css": ".card { color: red; }",
                "sort_field": "Word",
            },
        )
        return SampleCatalog(tmp_path).get("vocab")

    @pytest.fixture()
    def existing(self, col):
        model = col.models.add_existing(
            "Vocab",
            ["Word", "Meaning", "Example", "Word (audio)", "Word (audio filename)"],
            ["Recognise", "Recall"],
        )
        for template in model["tmpls"]:
            template["qfmt"] = "{{Word}}{{text:Word (audio filename)}}{{Word (audio)}}"
            template["afmt"] = "{{#Word (audio filename)}}x{{/Word (audio filename)}}"
        col.add_notes(
            model,
            _audio_note("a", "[sound:a.mp3]", "a.mp3"),
            _audio_note("b", "", "b b.mp3"),
            _audio_note("c", AudioTag.html5("c.mp3"), ""),
            _audio_note("d", "", ""),
        )
        return model

    def test_the_plan_says_so_in_one_line_and_asks_for_a_backup(
        self, col, audio_sample, existing
    ):
        plan = SampleInstaller(audio_sample).plan(col, InstallMode.UPDATE)

        assert plan.diff.fields_to_remove == ("Word (audio filename)",)
        assert plan.diff.fields_to_carry == (
            AudioCarry("Word (audio)", "Word (audio filename)"),
        )
        assert plan.needs_backup
        text = "\n".join(plan.describe())
        assert "make 1 audio fields play in every Anki app" in text
        assert "Word (audio filename)" in text
        assert "remove the field “Word (audio filename)”" not in text

    def test_notes_are_converted_before_the_field_goes(
        self, col, audio_sample, existing
    ):
        _install(col, audio_sample, InstallMode.UPDATE)

        audio = {n["Word"]: n["Word (audio)"] for n in col.notes.values()}
        assert audio == {
            "a": AudioTag.html5("a.mp3"),
            "b": AudioTag.html5("b b.mp3"),
            "c": AudioTag.html5("c.mp3"),
            "d": "",
        }
        assert col.log[:3] == [
            "undo_entry:Install sample: Vocab",
            "update_notes:[1, 2]",
            "update_dict:Vocab",
        ]
        assert col.log[-1] == "merge_undo:7"

    def test_the_templates_equal_the_spec_byte_for_byte(
        self, col, audio_sample, existing
    ):
        # The fake strips a removed field's references on save, as Anki does.
        _install(col, audio_sample, InstallMode.UPDATE)

        stored = col.models.by_name("Vocab")
        assert [f["name"] for f in stored["flds"]] == [
            "Word",
            "Meaning",
            "Example",
            "Word (audio)",
        ]
        assert [(t["name"], t["qfmt"], t["afmt"]) for t in stored["tmpls"]] == [
            (t["name"], t["front"], t["back"]) for t in self._TEMPLATES
        ]

    def test_running_it_again_changes_nothing(self, col, audio_sample, existing):
        _install(col, audio_sample, InstallMode.UPDATE)
        plan = SampleInstaller(audio_sample).plan(col, InstallMode.UPDATE)

        assert plan.diff.fields_to_remove == ()
        assert not plan.needs_backup


class TestABackendFailureMidOp:
    def test_rolls_back_and_leaves_no_empty_undo_step(self, col, sample):
        col.models.add_existing("Vocab", ["Word"], ["Recognise"])
        col.models.fail_update = True
        installer = SampleInstaller(sample)
        plan = installer.plan(col, InstallMode.UPDATE)

        with pytest.raises(RuntimeError, match="backend refused"):
            installer.apply(col, plan)

        assert col.log == [
            "undo_entry:Install sample: Vocab",
            "merge_undo:7",
            "undo",
        ]
        assert SMART_NOTES_CONFIG_KEY not in col.config


class TestAStaleSmartNotesEntry:
    def test_a_fresh_install_replaces_the_rows_left_by_a_deleted_note_type(
        self, col, sample
    ):
        col.config[SMART_NOTES_CONFIG_KEY] = {
            "note_types": [
                {
                    "note_type": "Vocab",
                    "fields": [
                        {"field": "Meaning", "prompt": "stale", "provider": "x"}
                    ],
                }
            ]
        }

        _install(col, sample, InstallMode.CREATE)

        [entry] = col.config[SMART_NOTES_CONFIG_KEY]["note_types"]
        rows = {r["field"]: r for r in entry["fields"]}
        assert rows["Meaning"]["prompt"] == "Define {{Word}}"
        assert rows["Meaning"]["provider"] == "x"


class TestCopy:
    def test_installs_beside_the_existing_note_type_without_touching_it(
        self, col, sample
    ):
        col.models.add_existing("Vocab", ["Word"], ["Card 1"], css="mine")

        plan, _ = _install(col, sample, InstallMode.COPY)

        assert plan.target_name == "Vocab (Omnia sample)"
        assert col.models.by_name("Vocab")["css"] == "mine"
        assert col.models.by_name("Vocab (Omnia sample)")["css"] == (
            ".card { color: red; }"
        )
        [entry] = col.config[SMART_NOTES_CONFIG_KEY]["note_types"]
        assert entry["note_type"] == "Vocab (Omnia sample)"

    def test_a_second_copy_gets_a_numbered_name(self, col, sample):
        col.models.add_existing("Vocab", ["Word"], ["Card 1"])
        col.models.add_existing("Vocab (Omnia sample)", ["Word"], ["Card 1"])

        plan = SampleInstaller(sample).plan(col, InstallMode.COPY)

        assert plan.target_name == "Vocab (Omnia sample 2)"

    def test_the_plan_describes_a_create(self, col, sample):
        col.models.add_existing("Vocab", ["Word"], ["Card 1"])

        lines = SampleInstaller(sample).plan(col, InstallMode.COPY).describe()

        assert lines[0] == "Create the note type “Vocab (Omnia sample)”."
        assert "Add its Smart Notes setup (2 field rules)." in lines
