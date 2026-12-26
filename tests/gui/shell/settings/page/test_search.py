"""Tests for what the settings page's search looks through."""

from __future__ import annotations

from dataclasses import replace

from omnia.core.components.config.fields import Band, Bands, ConfigField
from omnia.core.language.i18n import Text
from omnia.gui.shell.settings.page import SampleModel, SearchIndex, category_models
from tests.gui.shell.settings.page.fixtures import (
    feature,
    sample,
    sample_feature,
    section_tab,
)


def _index(fields=None, tabs=None) -> list[dict]:
    groups = [
        ("Reviewing", [feature("voice_answer", name="Voice Answer")]),
        ("AI", [feature("smart_notes", name="Smart Notes", custom=True)]),
    ]
    categories = category_models(groups, settings_tabs=tabs)
    return SearchIndex.build(categories, fields or {}).payload()


class TestTheIndex:
    def test_every_feature_is_found_by_name_where_it_lives(self):
        entries = _index()

        assert {
            "label": "Voice Answer",
            "where": "Reviewing",
            "pane": "voice_answer",
            "key": "",
            "tab": "",
        } in entries

    def test_a_sample_is_found_by_its_title_and_opens_its_pane(self):
        sample = SampleModel(
            id="vocab", title="AnkiVocabulary", summary="", status="", tone="green"
        )
        categories = category_models([], order=("Samples & study",), samples=[sample])

        entries = SearchIndex.build(categories, {}).payload()

        assert {
            "label": "AnkiVocabulary",
            "where": "Samples & study",
            "pane": "sample:vocab",
            "key": "",
            "tab": "",
        } in entries

    def test_a_sample_being_prepared_is_found_and_said_to_be(self):
        sample = SampleModel(
            id="draft",
            title="Draft",
            summary="",
            status="",
            tone="slate",
            hidden=True,
        )
        categories = category_models([], order=("Samples & study",), samples=[sample])

        entries = SearchIndex.build(categories, {}).payload()

        assert {
            "label": "Draft",
            "where": "Samples & study · in preparation",
            "pane": "sample:draft",
            "key": "",
            "tab": "",
        } in entries

    def test_samples_and_the_features_pane_are_found(self):
        categories = category_models(
            [],
            order=("Samples & study",),
            samples=[sample("vocab")],
            sample_features=[sample_feature()],
        )

        entries = SearchIndex.build(categories, {}).payload()

        def entry(label, where, pane, tab=""):
            return {"label": label, "where": where, "pane": pane, "key": "", "tab": tab}

        assert entry("Samples", "Samples & study", "samples:library") in entries
        assert (
            entry("Note type features", "Samples & study", "samples:features")
            in entries
        )
        assert (
            entry(
                "Conversation View",
                "Note type features",
                "samples:features",
                "thread_view",
            )
            in entries
        )

    def test_a_samples_own_feature_is_found_on_its_page(self):
        own = replace(sample("ielts"), features=(("band_estimate", "Band Estimate"),))
        categories = category_models([], order=("Samples & study",), samples=[own])

        entries = SearchIndex.build(categories, {}).payload()

        assert [e for e in entries if e["label"] == "Band Estimate"] == [
            {
                "label": "Band Estimate",
                "where": own.title,
                "pane": "sample:ielts",
                "key": "",
                "tab": "band_estimate",
            }
        ]

    def test_only_samples_being_prepared_list_no_samples_pane(self):
        categories = category_models(
            [],
            order=("Samples & study",),
            samples=[sample("draft", hidden=True)],
            sample_features=[sample_feature()],
        )

        panes = {e["pane"] for e in SearchIndex.build(categories, {}).payload()}

        assert panes == {"sample:draft", "omnia:sync", "omnia:assistant"}

    def test_a_categorys_settings_are_found_by_their_name(self):
        ai = [e for e in _index() if e["pane"] == "settings:AI"]

        assert ai == [
            {
                "label": "AI settings",
                "where": "AI",
                "pane": "settings:AI",
                "key": "",
                "tab": "",
            }
        ]

    def test_a_setting_on_a_settings_tab_opens_that_pane_on_that_tab(self):
        groups = [("Grading", [feature("answer_grading", name="Answer Grading")])]
        fields = {
            "display_interval": [ConfigField("show_interval", "Show it", "bool", False)]
        }
        categories = category_models(
            groups,
            settings_tabs={
                "Grading": [section_tab("display_interval", name="Interval")]
            },
        )

        entries = SearchIndex.build(categories, fields).payload()

        assert {
            "label": "Show it",
            "where": "Interval",
            "pane": "settings:Grading",
            "key": "show_interval",
            "tab": "display_interval",
        } in entries
        assert {
            "label": "Grading settings",
            "pane": "settings:Grading",
        }.items() <= next(
            e for e in entries if e["label"] == "Grading settings"
        ).items()

    def test_a_setting_is_found_by_its_label_under_its_feature_and_section(self):
        fields = {
            "voice_answer": [
                ConfigField(
                    "shortcut",
                    Text("Record shortcut", "Phím ghi âm"),
                    "text",
                    "",
                    section=Text("Recording", "Ghi âm"),
                ),
                ConfigField("language", "Language", "text", "en"),
            ]
        }
        entries = [e for e in _index(fields) if e["key"]]

        assert [(e["label"], e["where"], e["pane"], e["key"]) for e in entries] == [
            ("Record shortcut", "Voice Answer › Recording", "voice_answer", "shortcut"),
            ("Language", "Voice Answer", "voice_answer", "language"),
        ]

    def test_it_holds_the_current_language_and_never_help_text(self):
        from omnia.core.language import i18n

        i18n.set_language("vi")
        fields = {
            "voice_answer": [
                ConfigField(
                    "shortcut",
                    Text("Record shortcut", "Phím ghi âm"),
                    "text",
                    "",
                    help="Press once to start recording",
                )
            ]
        }
        entries = _index(fields)

        assert any(e["label"] == "Phím ghi âm" for e in entries)
        assert not any("Press once" in e["label"] + e["where"] for e in entries)

    def test_a_tracks_band_toggles_are_not_rows_of_their_own(self):
        bands = Bands(
            title="Track",
            cutoffs=("mid",),
            bands=(Band("a", "A", "on_a"), Band("b", "B", "on_b")),
        )
        fields = {
            "voice_answer": [
                ConfigField(
                    "mid", "Mid", "float", 0.5, minimum=0.0, maximum=1.0, bands=bands
                ),
                ConfigField("a", "A band", "choice", "on_a", choices=("on_a", "no")),
                ConfigField("b", "B band", "choice", "on_b", choices=("on_b", "no")),
            ]
        }

        keys = [e["key"] for e in _index(fields) if e["key"]]

        assert keys == ["mid"]


class TestTheClippersPage:
    """Found by its name, and by what it holds that a reader looks for by name."""

    def _entries(self) -> list:
        from omnia.gui.shell.settings.categories import category_order
        from omnia.gui.shell.settings.page import SearchIndex, category_models

        return [
            entry
            for entry in SearchIndex.build(
                category_models([], order=category_order()), {}
            ).entries
            if entry.pane == "ai:features"
        ]

    def test_it_and_word_lookup_lead_to_its_tab(self):
        found = {entry.label: entry for entry in self._entries()}

        assert found["AI features"].where == "AI"
        assert (found["Clippers"].where, found["Clippers"].tab) == (
            "AI features",
            "clippers",
        )
        assert (found["Word Lookup"].where, found["Word Lookup"].tab) == (
            "Clippers",
            "clippers",
        )
        assert "Service port" in found and "Fix a phrase" in found
