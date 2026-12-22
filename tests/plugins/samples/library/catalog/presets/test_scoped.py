"""A sample's ``settings``: what it presets per feature, card and note type (ADR-129).

The block is read strictly: a feature, key or card the library would write somewhere nobody
reads is a broken sample, never a preset quietly dropped. What each scope gets and which ones
are switched is pinned here; how it is written is pinned with the link (``install``).
"""

from __future__ import annotations

import pytest

from omnia.plugins.samples.library.catalog import (
    FeaturePresets,
    ManifestError,
    Sample,
    ScopedPreset,
)
from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.plugins.samples.library.library_fakes import write_sample


class TestTheManifestBlock:
    """The manifest's ``settings``, checked against the sample's own note type."""

    def test_a_sample_without_one_presets_nothing(self, tmp_path):
        assert Sample.load(write_sample(tmp_path)).manifest.settings.is_empty

    def test_each_feature_is_read_in_the_manifests_order(self, tmp_path):
        settings = {
            "auto_flip": {"off": [""]},
            "answer_grading": {"cards": {"Recall": {"choice_slow_seconds": 30}}},
        }
        sample = Sample.load(write_sample(tmp_path, manifest={"settings": settings}))

        presets = sample.manifest.settings.by_section
        assert list(presets) == ["auto_flip", "answer_grading"]
        assert presets["auto_flip"] == ScopedPreset(off=("",))
        assert presets["answer_grading"].cards == {
            "Recall": {"choice_slow_seconds": 30}
        }

    @pytest.mark.parametrize(
        "settings, message",
        [
            (
                {"voice_answer": {"cards": {"*": {"answer_fields": "Word, Nope"}}}},
                "settings 'voice_answer' names fields that do not exist: \\['Nope'\\]",
            ),
            (
                {
                    "voice_answer": {
                        "cards": {"Recall": {"done_items": [{"field": "Nope"}]}}
                    }
                },
                "names fields that do not exist",
            ),
            (
                {"answer_grading": {"cards": {"Nope": {"threshold": 0.5}}}},
                "settings 'answer_grading' names templates that do not exist",
            ),
            ({"audio_speed": {"off": ["Nope"]}}, "names templates that do not exist"),
        ],
    )
    def test_a_name_the_note_type_lacks_refuses_the_sample(
        self, tmp_path, settings, message
    ):
        folder = write_sample(tmp_path, manifest={"settings": settings})

        with pytest.raises(ManifestError, match=message):
            Sample.load(folder)

    def test_a_preset_without_a_note_type_is_refused(self, tmp_path):
        folder = tmp_path / "soon"
        folder.mkdir()
        manifest = {
            "id": "soon",
            "title": "Soon",
            "version": "1",
            "settings": {"auto_flip": {"off": [""]}},
        }
        SampleDocument(manifest).write(folder / DOCUMENT_FILE)

        with pytest.raises(ManifestError, match="need a note type"):
            Sample.load(folder)


class TestAMalformedBlock:
    @pytest.mark.parametrize(
        "data, message",
        [
            ("Back", "must map a feature to its preset"),
            ({"overdue_guard": {"off": [""]}}, "cannot preset: \\['overdue_guard'\\]"),
            ({"auto_flip": "off"}, "'auto_flip' must be an object"),
            ({"auto_flip": {"of": [""]}}, "unknown keys: \\['of'\\]"),
            ({"auto_flip": {}}, "presets nothing"),
            ({"auto_flip": {"cards": {}}}, "presets nothing"),
            ({"auto_flip": {"cards": ["A"]}}, "'cards' must map card templates"),
            ({"auto_flip": {"cards": {"": {}}}}, "'cards' names a card template"),
            ({"auto_flip": {"cards": {"A": 1}}}, "card 'A' must be an object"),
            (
                {"auto_flip": {"cards": {"A": {"rate": 1.2}}}},
                "unknown keys: \\['rate'\\]",
            ),
            (
                {"auto_flip": {"cards": {"A": {"mode": ["auto"]}}}},
                "'mode' must be a single value",
            ),
            ({"auto_flip": {"cards": {"*": {}, "A": {}}}}, "stands alone"),
            ({"auto_flip": {"off": "Exam"}}, "'off' must list"),
            ({"auto_flip": {"off": [1]}}, "'off' must list"),
            ({"auto_flip": {"off": ["*"]}}, "the note type as '', not '\\*'"),
            ({"auto_flip": {"off": ["A", "A"]}}, "names a scope twice"),
            (
                {"voice_answer": {"cards": {"A": {"answer_fields": ["Back"]}}}},
                "'answer_fields' must name fields as text",
            ),
            (
                {"voice_answer": {"cards": {"A": {"done_items": "Synonyms"}}}},
                "'done_items' must list objects",
            ),
            (
                {"voice_answer": {"cards": {"A": {"done_items": [{"items": {}}]}}}},
                "name a field",
            ),
        ],
    )
    def test_it_is_refused_naming_what_is_wrong(self, data, message):
        with pytest.raises(ManifestError, match=message):
            FeaturePresets.from_dict(data)

    def test_absent_it_presets_nothing(self):
        assert FeaturePresets.from_dict(None).is_empty


class TestScopes:
    """``scopes`` says what each scope gets, ``switches`` which ones the write switches."""

    def test_every_card_is_the_note_types_own(self):
        preset = ScopedPreset(cards={"*": {"mode": "semi_auto"}})

        assert preset.scopes() == {"": {"mode": "semi_auto"}}
        assert preset.switches() == {}

    def test_naming_a_card_presets_its_values_and_switches_nothing(self):
        preset = ScopedPreset(cards={"Exam": {"choice_slow_seconds": 0}})

        assert preset.scopes() == {"Exam": {"choice_slow_seconds": 0}}
        assert preset.switches() == {}

    def test_a_scope_switched_off_is_made_empty_and_off(self):
        assert ScopedPreset(off=("",)).scopes() == {"": {}}
        assert ScopedPreset(off=("",)).switches() == {"": False}
        assert ScopedPreset(off=("Exam",)).scopes() == {"Exam": {}}
        assert ScopedPreset(off=("Exam",)).switches() == {"Exam": False}

    def test_with_the_note_type_off_only_the_named_cards_run(self):
        # AnkiVocabulary's Voice Answer: only its two vocabulary cards are answered aloud.
        preset = ScopedPreset(cards={"m2w": {"stem": False}, "w2m": {}}, off=("",))

        assert preset.scopes() == {"": {}, "m2w": {"stem": False}, "w2m": {}}
        assert list(preset.scopes()) == ["", "m2w", "w2m"]
        assert preset.switches() == {"": False, "m2w": True, "w2m": True}

    def test_a_named_card_switched_off_keeps_its_values_and_stays_off(self):
        preset = ScopedPreset(cards={"Exam": {"rate": 1.0}}, off=("", "Exam"))

        assert preset.scopes() == {"": {}, "Exam": {"rate": 1.0}}
        assert preset.switches() == {"": False, "Exam": False}

    def test_the_note_type_comes_first(self):
        preset = ScopedPreset(cards={"A": {}}, off=("B", ""))

        assert list(preset.scopes()) == ["", "A", "B"]

    def test_an_empty_preset_has_no_scope(self):
        assert ScopedPreset().is_empty
        assert ScopedPreset().scopes() == {} and ScopedPreset().switches() == {}


class TestNames:
    """What a preset names: fields of the note type and its card templates."""

    def test_the_fields_its_values_name(self):
        preset = FeaturePresets.from_dict(
            {
                "voice_answer": {
                    "cards": {
                        "A": {
                            "answer_fields": "Meaning, Example",
                            "key_phrases_field": "Word",
                            "lead_in_fields": "",
                            "language": "en",
                        },
                        "B": {"done_items": [{"field": "Synonyms"}]},
                    }
                }
            }
        ).by_section["voice_answer"]

        assert preset.field_names() == {"Meaning", "Example", "Word", "Synonyms"}

    def test_done_items_are_read_as_item_sources(self):
        preset = FeaturePresets.from_dict(
            {
                "voice_answer": {
                    "cards": {
                        "w2m": {
                            "done_enabled": True,
                            "done_items": [
                                {"field": "Synonyms"},
                                {"field": "Antonyms"},
                            ],
                        }
                    }
                }
            }
        ).by_section["voice_answer"]

        auto = {"mode": "auto"}
        assert preset.scopes()["w2m"] == {
            "done_enabled": True,
            "done_items": [
                {"field": "Synonyms", "items": auto, "answer_part": auto},
                {"field": "Antonyms", "items": auto, "answer_part": auto},
            ],
        }

    def test_the_card_templates_it_names(self):
        preset = ScopedPreset(cards={"A": {}}, off=("", "B"))

        assert preset.template_names() == {"A", "B"}
        assert ScopedPreset(cards={"*": {}}).template_names() == set()
