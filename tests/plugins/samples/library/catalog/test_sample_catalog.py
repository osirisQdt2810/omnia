"""Reading ``samples/<id>/``: what makes a sample valid, and what happens to one that is not.

A broken sample must never be offered: the library would then be the thing that half-installs
a note type, or installs Smart Notes chains that call a tool nobody shipped. So every rule the
catalog enforces is pinned here, and so is the other half — that one broken folder costs only
itself, never the list.
"""

from __future__ import annotations

import json
import logging

import pytest

from omnia.plugins.samples.library.catalog import (
    ManifestError,
    Sample,
    SampleCatalog,
    SampleFeatureDecl,
    VoiceAnswerFields,
    parse_version,
)
from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from omnia.plugins.samples.library.install.note_type import (
    NoteTypeSpec,
    NoteTypeSpecError,
)
from omnia.plugins.samples.library.install.retired_fields import (
    FieldRemoval,
    FieldRename,
    RetiredFields,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.library_fakes import write_sample


class TestDefaultRoot:
    """``samples/`` sits beside the add-on once deployed, and in ``docs/`` in a checkout."""

    def test_the_checkout_reads_the_repo_samples(self):
        assert SampleCatalog.default_root() == REPO_ROOT / "docs" / "samples"

    def test_a_deployed_samples_folder_wins(self, deployed_addon):
        (deployed_addon / "samples").mkdir()
        (deployed_addon.parents[1] / "docs" / "samples").mkdir(
            parents=True
        )  # a checkout

        assert SampleCatalog.default_root() == deployed_addon / "samples"


class TestCatalogListing:
    def test_a_valid_sample_is_listed_with_everything_it_installs(self, tmp_path):
        write_sample(tmp_path)

        [sample] = SampleCatalog(tmp_path).samples()

        assert sample.id == "vocab"
        assert sample.installable
        assert sample.note_type is not None
        assert sample.note_type.fields[0] == "Word"
        assert sample.smart_notes_entry["base_field"] == "Word"
        assert set(sample.tools) == {"say-it"}
        assert sample.guide.startswith("# Guide")

    def test_hidden_samples_are_listed_only_when_asked_for(self, tmp_path):
        write_sample(tmp_path, "vocab")
        write_sample(tmp_path, "secret", manifest={"hidden": True, "title": "Secret"})
        catalog = SampleCatalog(tmp_path)

        assert [s.id for s in catalog.samples()] == ["vocab"]
        assert [s.id for s in catalog.samples(include_hidden=True)] == [
            "secret",
            "vocab",
        ]

    def test_get_finds_a_hidden_sample_too(self, tmp_path):
        write_sample(tmp_path, "secret", manifest={"hidden": True})

        assert SampleCatalog(tmp_path).get("secret") is not None
        assert SampleCatalog(tmp_path).get("nope") is None

    def test_samples_are_sorted_by_title(self, tmp_path):
        write_sample(tmp_path, "b-sample", manifest={"title": "zeta"})
        write_sample(tmp_path, "a-sample", manifest={"title": "Alpha"})

        assert [s.title for s in SampleCatalog(tmp_path).samples()] == ["Alpha", "zeta"]

    def test_a_folder_without_a_sample_document_is_not_a_sample(self, tmp_path):
        (tmp_path / "notes").mkdir()
        # the layout before sample.md is not read either
        (tmp_path / "notes" / "manifest.json").write_text(
            json.dumps({"id": "notes", "title": "Notes", "version": "1"}),
            encoding="utf-8",
        )

        catalog = SampleCatalog(tmp_path)

        assert catalog.samples() == []
        assert catalog.broken == {}

    def test_a_missing_root_is_an_empty_library(self, tmp_path):
        assert SampleCatalog(tmp_path / "absent").samples() == []


class TestPlaceholderSample:
    def test_a_guide_only_sample_lists_but_cannot_install(self, tmp_path):
        folder = tmp_path / "soon"
        folder.mkdir()
        manifest = {"id": "soon", "title": "Soon", "version": "0.1.0", "hidden": True}
        SampleDocument(manifest).write(folder / DOCUMENT_FILE)
        (folder / "guide.md").write_text("coming soon", encoding="utf-8")

        sample = SampleCatalog(tmp_path).get("soon")

        assert sample is not None
        assert not sample.installable
        assert sample.guide == "coming soon"

    def test_tools_without_a_note_type_are_refused(self, tmp_path):
        folder = tmp_path / "soon"
        folder.mkdir()
        manifest = {"id": "soon", "title": "Soon", "version": "1"}
        SampleDocument(manifest, tools={"x": "X = 1\n"}).write(folder / DOCUMENT_FILE)

        with pytest.raises(ManifestError, match="need a note type"):
            Sample.load(folder)


class TestGuideLanguages:
    """``guide`` is the English guide; ``guides`` adds translations, inside the folder."""

    def test_an_older_manifest_has_its_english_guide_only(self, tmp_path):
        write_sample(tmp_path)

        sample = SampleCatalog(tmp_path).get("vocab")

        assert sample.languages == ("en",)
        assert sample.guide_in("vi") == sample.guide

    def test_a_translation_is_read_and_listed_after_english(self, tmp_path):
        folder = write_sample(
            tmp_path,
            manifest={"guides": {"vi": "guide.vi.md", "en": "guide.md"}},
        )
        (folder / "guide.vi.md").write_text("# Hướng dẫn\n", encoding="utf-8")

        sample = SampleCatalog(tmp_path).get("vocab")

        assert sample.languages == ("en", "vi")
        assert sample.guide_in("vi") == "# Hướng dẫn\n"
        assert sample.guide.startswith("# Guide")

    def test_a_missing_translation_is_simply_not_offered(self, tmp_path):
        write_sample(tmp_path, manifest={"guides": {"vi": "guide.vi.md"}})

        sample = SampleCatalog(tmp_path).get("vocab")

        assert sample.languages == ("en",)
        assert sample.guide_in("vi").startswith("# Guide")

    def test_guides_may_name_the_english_file_too(self, tmp_path):
        folder = write_sample(tmp_path, manifest={"guides": {"en": "intro.md"}})
        (folder / "intro.md").write_text("# Intro\n", encoding="utf-8")

        assert SampleCatalog(tmp_path).get("vocab").guide == "# Intro\n"


class TestSummaryLanguages:
    """``summary`` is English; ``summaries`` adds its Vietnamese, shown in the Samples list."""

    def test_the_vietnamese_summary_is_carried_beside_the_english(self, tmp_path):
        from omnia.core.language import i18n

        write_sample(
            tmp_path,
            manifest={"summary": "A note type.", "summaries": {"vi": "Một note type."}},
        )
        summary = SampleCatalog(tmp_path).get("vocab").manifest.summary

        assert summary == "A note type."
        i18n.set_language("vi")
        assert i18n.tr(summary) == "Một note type."

    def test_an_older_manifest_reads_english_in_both(self, tmp_path):
        from omnia.core.language import i18n

        write_sample(tmp_path, manifest={"summary": "A note type."})
        i18n.set_language("vi")

        assert i18n.tr(SampleCatalog(tmp_path).get("vocab").manifest.summary) == (
            "A note type."
        )


class TestBrokenSamplesAreSkipped:
    """Each case is one way a sample can be broken; each must cost only that sample."""

    @pytest.mark.parametrize(
        ("overrides", "reason"),
        [
            ({"manifest": {"id": "other"}}, "must be the folder's name"),
            ({"manifest": {"version": "one"}}, "must look like 1.0.0"),
            ({"manifest": {"manifest_version": 99}}, "newer than this Omnia"),
            ({"manifest": {"hidden": "yes"}}, "'hidden'"),
            ({"manifest": {"title": ""}}, "'title'"),
            (
                {"manifest": {"smart_notes": "../../x.json"}},
                "outside the sample folder",
            ),
            (
                {"manifest": {"guides": {"vi": "../guide.vi.md"}}},
                "outside the sample folder",
            ),
            ({"manifest": {"guides": {"vie": "guide.vi.md"}}}, "language code"),
            ({"manifest": {"guides": {"vi": ""}}}, "name a file"),
            ({"manifest": {"guides": ["guide.vi.md"]}}, "'guides' must map"),
            ({"manifest": {"summaries": ["x"]}}, "'summaries' must map"),
            ({"manifest": {"summaries": {"vi": 3}}}, "'summaries' must map 'vi'"),
            ({"tools": {}}, "does not ship"),
            (
                {"manifest": {"word_mastery": {"templates": {"No such card": {}}}}},
                "templates that do not exist",
            ),
            (
                {
                    "manifest": {
                        "word_mastery": {
                            "templates": {"Recall": {"unlocks_after": "Ghost"}}
                        }
                    }
                },
                "templates that do not exist",
            ),
            (
                {
                    "manifest": {
                        "word_mastery": {
                            "templates": {"Recall": {"answer_field": "Ghost"}}
                        }
                    }
                },
                "fields that do not exist",
            ),
            ({"manifest": {"word_mastery": {"answer_field": "Word"}}}, "unknown keys"),
            (
                {
                    "manifest": {
                        "word_mastery": {"templates": {"Recall": {"answer_feild": "W"}}}
                    }
                },
                "unknown keys",
            ),
            (
                {
                    "manifest": {
                        "word_mastery": {"templates": {"Recall": {"swap_mask": "on"}}}
                    }
                },
                "true or false",
            ),
            (
                {
                    "manifest": {
                        "word_mastery": {"templates": {"Recall": {"answer_mode": 3}}}
                    }
                },
                "'answer_mode'",
            ),
            (
                {
                    "entry": {
                        "note_type": "Vocab",
                        "fields": [{"field": "Not a field"}],
                    }
                },
                "unknown field",
            ),
            (
                {
                    "entry": {
                        "note_type": "Vocab",
                        "fields": [{"field": "Meaning"}, {"field": "Meaning"}],
                    }
                },
                "two Smart Notes rows",
            ),
            (
                {
                    "entry": {
                        "note_type": "Vocab",
                        "base_field": "Ghost",
                        "fields": [],
                    }
                },
                "base field",
            ),
            (
                {
                    "note_type": {
                        "name": "Vocab",
                        "fields": [],
                        "templates": [],
                        "css": "",
                    }
                },
                "has no fields",
            ),
        ],
    )
    def test_a_broken_sample_is_left_out_with_its_reason(
        self, tmp_path, overrides, reason
    ):
        write_sample(tmp_path, "good")
        write_sample(tmp_path, "bad", **overrides)

        catalog = SampleCatalog(tmp_path)

        assert [s.id for s in catalog.samples(include_hidden=True)] == ["good"]
        assert reason in catalog.broken["bad"]

    def test_invalid_json_is_skipped_and_logged(self, tmp_path, caplog):
        write_sample(tmp_path, "bad")
        (tmp_path / "bad" / DOCUMENT_FILE).write_text(
            "# Bad\n\n## Manifest\n\n```json manifest\n{nope\n```\n", encoding="utf-8"
        )

        with caplog.at_level(logging.WARNING):
            catalog = SampleCatalog(tmp_path, log=logging.getLogger("test.samples"))

        assert catalog.samples() == []
        assert "not valid JSON" in catalog.broken["bad"]
        assert "skipped the sample 'bad'" in caplog.text

    @pytest.mark.parametrize(
        ("old", "new", "reason"),
        [
            # prose a person typed between two blocks would vanish on the next export
            ("## Styling", "Styling notes", "sample.md: line 70: only headings"),
            ("```css", "```scss", "sample.md: line 72: expected a block opened with"),
            ("### say-it", "### Say It", "not usable tool names: ['Say It']"),
            ("## Manifest", "## Metadata", "sample.md: line 3: expected '## Manifest'"),
        ],
    )
    def test_a_malformed_document_is_skipped_with_its_line(
        self, tmp_path, old, new, reason
    ):
        document = write_sample(tmp_path, "bad") / DOCUMENT_FILE
        text = document.read_text(encoding="utf-8")
        assert text.count(old) == 1
        document.write_text(text.replace(old, new), encoding="utf-8")

        catalog = SampleCatalog(tmp_path)

        assert catalog.samples() == []
        assert reason in catalog.broken["bad"]


class TestVersions:
    def test_versions_compare_numerically(self):
        assert parse_version("1.10.0") > parse_version("1.9.3")

    def test_trailing_zeros_do_not_make_a_version_newer(self):
        assert parse_version("1.0.0") == parse_version("1")

    def test_a_newer_manifest_is_newer_than_the_installed_version(self, tmp_path):
        write_sample(tmp_path, manifest={"version": "1.2.0"})
        manifest = SampleCatalog(tmp_path).get("vocab").manifest

        assert manifest.is_newer_than("1.1.9")
        assert not manifest.is_newer_than("1.2")
        assert manifest.is_newer_than(
            "garbage"
        )  # an unreadable record offers the update


class TestNoteTypeSpec:
    def _data(self, **overrides):
        data = {
            "name": "N",
            "fields": ["A", "B"],
            "templates": [{"name": "Card", "front": "{{A}}", "back": "{{B}}"}],
            "css": "",
            "sort_field": "B",
        }
        data.update(overrides)
        return data

    def test_round_trips_through_its_json_shape(self):
        spec = NoteTypeSpec.from_dict(self._data())

        assert NoteTypeSpec.from_dict(spec.to_dict()) == spec
        assert spec.sort_index == 1

    def test_a_missing_sort_field_defaults_to_the_first_field(self):
        assert NoteTypeSpec.from_dict(self._data(sort_field="")).sort_field == "A"

    @pytest.mark.parametrize(
        ("overrides", "message"),
        [
            ({"fields": ["A", "a"]}, "appears twice"),
            ({"sort_field": "Z"}, "sort field"),
            ({"templates": []}, "no card templates"),
            ({"name": " "}, "no name"),
            ({"fields": "A"}, "list of field names"),
            ({"css": 3}, "'css' must be a string"),
        ],
    )
    def test_an_unusable_shape_is_refused(self, overrides, message):
        with pytest.raises(NoteTypeSpecError, match=message):
            NoteTypeSpec.from_dict(self._data(**overrides))

    def test_reads_the_shape_out_of_ankis_note_type_dict(self):
        model = {
            "name": "N",
            "id": 123,
            "usn": 5,
            "flds": [{"name": "A", "ord": 0}, {"name": "B", "ord": 1}],
            "tmpls": [{"name": "Card", "qfmt": "Q", "afmt": "A"}],
            "css": ".c{}",
            "sortf": 1,
        }

        spec = NoteTypeSpec.from_anki_model(model)

        assert spec.fields == ("A", "B")
        assert spec.templates[0].front == "Q"
        assert spec.sort_field == "B"
        assert "id" not in spec.to_dict()  # the collection's own stamps never travel

    def test_a_cloze_note_type_is_refused(self):
        # A spec carries no kind yet; rebuilt as standard, a cloze note type loses its cards.
        model = {"name": "C", "type": 1, "flds": [{"name": "Text"}], "tmpls": []}

        with pytest.raises(NoteTypeSpecError, match="cloze"):
            NoteTypeSpec.from_anki_model(model)

    def test_gap_refs_read_every_tag_form(self):
        spec = NoteTypeSpec.from_dict(
            self._data(
                templates=[
                    {
                        "name": "Card",
                        "front": "{{A}} {{#B}}x{{/B}} {{^C}}y{{/C}}",
                        "back": "{{FrontSide}}{{text:D}} {{edit:hint:E}}",
                    }
                ]
            )
        )

        refs = spec.templates[0].gap_refs()

        assert {"A", "D", "E"} <= refs
        assert not {"B", "C"} & refs  # a section only tests its field

    def test_a_field_shown_only_inside_its_own_section_leaves_no_gap(self):
        spec = NoteTypeSpec.from_dict(
            self._data(
                templates=[
                    {
                        "name": "Card",
                        "front": "{{#F}}<div>{{F}}</div>{{/F}} {{#A}}{{G}}{{/A}}",
                        "back": "{{#H}}{{H}}{{/H}} {{H}}",
                    }
                ]
            )
        )

        refs = spec.templates[0].gap_refs()

        assert "F" not in refs
        assert "G" in refs  # inside another field's section: empty G still leaves a gap
        assert "H" in refs  # guarded once, shown bare once


class TestSampleIds:
    def test_a_long_id_is_fine_even_past_the_tool_slug_limit(self, tmp_path):
        long_id = "a-" + "x" * 50
        write_sample(tmp_path, long_id)

        assert SampleCatalog(tmp_path).get(long_id) is not None


class TestFeatureDeclarations:
    """The manifest's ``features``: only its shape is the catalog's to check (ADR-040)."""

    def test_a_sample_without_features_declares_none(self, tmp_path):
        assert Sample.load(write_sample(tmp_path)).manifest.features == ()

    def test_each_declaration_is_read_in_order(self, tmp_path):
        features = {
            "thread_view": {"note_type": {"question_field": "Word"}},
            "other": {"default_on": False, "later_key": 1},
        }
        sample = Sample.load(write_sample(tmp_path, manifest={"features": features}))

        assert sample.manifest.features == (
            SampleFeatureDecl("thread_view", True, {"question_field": "Word"}),
            SampleFeatureDecl("other", False, {}),
        )

    @pytest.mark.parametrize(
        "features, message",
        [
            ([], "'features' must map"),
            ({"Bad-Id": {}}, "not a feature id"),
            ({"thread_view": True}, "must be an object"),
            ({"thread_view": {"default_on": "yes"}}, "'default_on'"),
            ({"thread_view": {"note_type": ["Prompt"]}}, "'note_type'"),
        ],
    )
    def test_a_malformed_block_is_refused(self, features, message):
        with pytest.raises(ManifestError, match=message):
            SampleFeatureDecl.all_from(features)


class TestRetiredFields:
    """``field_renames`` / ``field_removals``: what goes is gone, what takes over is there."""

    def test_a_sample_without_them_retires_nothing(self, tmp_path):
        assert Sample.load(write_sample(tmp_path)).manifest.retired_fields == (
            RetiredFields()
        )

    def test_each_rename_and_removal_is_read_in_order(self, tmp_path):
        manifest = {
            "field_renames": [{"from": "Meaning (long)", "to": "Meaning"}],
            "field_removals": [
                {"field": "Old note"},
                {"field": "Gloss", "into": "Word"},
            ],
        }
        sample = Sample.load(write_sample(tmp_path, manifest=manifest))

        assert sample.manifest.retired_fields == RetiredFields(
            renames=(FieldRename("Meaning (long)", "Meaning"),),
            removals=(FieldRemoval("Old note"), FieldRemoval("Gloss", "Word")),
        )

    @pytest.mark.parametrize(
        "manifest, message",
        [
            ({"field_renames": {"from": "A", "to": "B"}}, "must be a list of objects"),
            ({"field_renames": [{"from": "A", "to": "A"}]}, "must change the name"),
            ({"field_renames": [{"from": "A", "to": "Missing"}]}, "to a missing field"),
            ({"field_renames": [{"from": "Example", "to": "Meaning"}]}, "still there"),
            ({"field_removals": ["Old"]}, "must be a list of objects"),
            ({"field_removals": [{"into": "Word"}]}, "field"),
            ({"field_removals": [{"field": "Old", "into": "Old"}]}, "to itself"),
            ({"field_removals": [{"field": "Old", "into": "Gone"}]}, "missing field"),
            ({"field_removals": [{"field": "Example"}]}, "still there"),
            ({"field_removals": [{"field": "Old", "carry": "zip"}]}, "'carry'"),
            (
                {"field_removals": [{"field": "Old", "carry": "html5_audio"}]},
                "must name the audio field",
            ),
        ],
    )
    def test_a_malformed_entry_refuses_the_sample(self, tmp_path, manifest, message):
        folder = write_sample(tmp_path, manifest=manifest)

        with pytest.raises(ManifestError, match=message):
            Sample.load(folder)


class TestVoiceAnswerPreset:
    """The manifest's ``voice_answer``: fields of the sample's own note type, and nothing else."""

    def test_a_sample_without_one_presets_nothing(self, tmp_path):
        assert Sample.load(write_sample(tmp_path)).manifest.voice_answer.is_empty

    def test_the_preset_is_read_and_names_its_fields(self, tmp_path):
        preset = {"answer_fields": "Meaning, Example", "key_phrases_field": "Word"}
        sample = Sample.load(write_sample(tmp_path, manifest={"voice_answer": preset}))

        voice = sample.manifest.voice_answer
        assert dict(voice.values) == preset
        assert voice.field_names() == {"Meaning", "Example", "Word"}

    def test_a_card_the_note_type_lacks_refuses_the_sample(self, tmp_path):
        folder = write_sample(
            tmp_path, manifest={"voice_answer": {"cards": {"Nope": {}}}}
        )
        with pytest.raises(ManifestError, match="voice_answer names templates"):
            Sample.load(folder)

    def test_a_field_the_note_type_lacks_refuses_the_sample(self, tmp_path):
        folder = write_sample(
            tmp_path, manifest={"voice_answer": {"answer_fields": "Nope"}}
        )
        with pytest.raises(ManifestError, match="voice_answer names fields"):
            Sample.load(folder)

    @pytest.mark.parametrize(
        "data, message",
        [
            ("Back", "must be an object"),
            ({"language": "en"}, "unknown keys"),
            ({"answer_fields": ["Back"]}, "'answer_fields'"),
            ({"cards": {"A": {"nope": 1}}}, "unknown keys"),
            ({"cards": {"A": {"stem": "no"}}}, "'stem' must be true or false"),
            (
                {"cards": {"A": {"done_enabled": 1}}},
                "'done_enabled' must be true or false",
            ),
            ({"cards": {"A": {"done_items": "Synonyms"}}}, "'done_items' must list"),
            ({"cards": {"A": {"done_items": [{"items": {}}]}}}, "name a field"),
            ({"cards": {"*": {}, "A": {}}}, "stands alone"),
            ({"cards": {}}, "must map card templates"),
            ({"cards": {"A": {}}, "answer_fields": "Back"}, "'cards' stands alone"),
        ],
    )
    def test_a_malformed_preset_is_refused(self, data, message):
        with pytest.raises(ManifestError, match=message):
            VoiceAnswerFields.from_dict(data)

    def test_a_cards_done_items_are_read_as_item_sources(self):
        voice = VoiceAnswerFields.from_dict(
            {
                "cards": {
                    "w2m": {
                        "done_enabled": True,
                        "done_items": [{"field": "Synonyms"}, {"field": "Antonyms"}],
                    }
                }
            }
        )

        auto = {"mode": "auto"}
        assert voice.scopes()["w2m"] == {
            "done_enabled": True,
            "done_items": [
                {"field": "Synonyms", "items": auto, "answer_part": auto},
                {"field": "Antonyms", "items": auto, "answer_part": auto},
            ],
        }
        assert voice.field_names() == {"Synonyms", "Antonyms"}

    def test_a_done_items_field_the_note_type_lacks_refuses_the_sample(self, tmp_path):
        preset = {"cards": {"Recall": {"done_items": [{"field": "Nope"}]}}}
        folder = write_sample(tmp_path, manifest={"voice_answer": preset})
        with pytest.raises(ManifestError, match="voice_answer names fields"):
            Sample.load(folder)

    def test_the_keys_alone_are_the_note_types_own(self):
        voice = VoiceAnswerFields({"answer_fields": "Back", "key_phrases_field": "K"})

        assert voice.scopes() == {
            "": {"answer_fields": "Back", "key_phrases_field": "K"}
        }
        assert VoiceAnswerFields().scopes() == {}

    def test_naming_cards_answers_only_those_by_voice(self):
        voice = VoiceAnswerFields(cards={"m2w": {"stem": False}})

        assert voice.scopes() == {"": {}, "m2w": {"stem": False}}
        assert voice.switches() == {"": False, "m2w": True}

    def test_without_named_cards_there_is_no_switch(self):
        assert VoiceAnswerFields({"answer_fields": "Back"}).switches() == {}
        assert VoiceAnswerFields(cards={"*": {"stem": False}}).switches() == {}
        assert VoiceAnswerFields().switches() == {}
