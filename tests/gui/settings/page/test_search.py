"""Tests for what the settings page's search looks through."""

from __future__ import annotations

from omnia.core.i18n import Text
from omnia.core.plugin import Band, Bands, ConfigField
from omnia.gui.settings.page import SearchIndex, category_models
from tests.gui.settings.page.fixtures import feature


def _index(fields=None, settings=()) -> list[dict]:
    groups = [
        ("Reviewing", [feature("voice_answer", name="Voice Answer")]),
        ("AI", [feature("smart_notes", name="Smart Notes", custom=True)]),
    ]
    categories = category_models(groups, settings_categories=settings)
    return SearchIndex.build(categories, fields or {}).payload()


class TestTheIndex:
    def test_every_feature_is_found_by_name_where_it_lives(self):
        entries = _index()

        assert {
            "label": "Voice Answer",
            "where": "Reviewing",
            "pane": "voice_answer",
            "key": "",
            "action": "",
            "target": "",
        } in entries

    def test_every_window_is_found_with_its_op_and_category(self):
        ai = [e for e in _index() if e["action"] == "ai-settings"]

        assert ai == [
            {
                "label": "Settings",
                "where": "AI",
                "pane": "",
                "key": "",
                "action": "ai-settings",
                "target": "AI",
            }
        ]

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
        from omnia.core import i18n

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
