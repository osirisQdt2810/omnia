"""The feature's form edited for one note type: its rows, values and what is stored."""

from __future__ import annotations

import omnia.plugins  # noqa: F401 — registers plugins so config_model resolves
from omnia.core.components.config.schema import schema_from_model
from omnia.gui.shell.settings.note_types import NoteTypePanel
from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings


def _typed(override=None) -> NoteTypePanel:
    fields = schema_from_model(AnswerGradingSettings)
    return NoteTypePanel(fields, {"threshold": 0.7}, override or {})


def _flip_payload(override=None) -> dict:
    return NoteTypePanel(
        schema_from_model(AutoFlipSettings), {"mode": "auto"}, override or {}
    ).payload(
        plugin_id="auto_flip",
        name="Auto Flip",
        note_type={"id": "42", "card": "", "name": "Basic", "label": "Basic"},
        stored=bool(override),
    )


class TestRows:
    def test_every_field_is_drawn_each_flagged_overridable_or_not(self):
        fields = _flip_payload()["fields"]
        assert [f["key"] for f in fields] == [
            f.key for f in schema_from_model(AutoFlipSettings)
        ]
        assert all(isinstance(f["overridable"], bool) for f in fields)
        assert [f["key"] for f in fields if f["overridable"]] == [
            "mode",
            "delay_question_seconds",
            "delay_answer_seconds",
        ]

    def test_a_track_owns_its_cutoffs_and_bands(self):
        assert _typed().owned_keys() == {
            "threshold": [
                "threshold",
                "again_threshold",
                "high_threshold",
                "again_ease",
                "fail_ease",
                "pass_ease",
                "high_ease",
            ],
            "choice_hard_from": ["choice_hard_from", "choice_good_from"],
            "choice_slow_seconds": ["choice_slow_seconds"],
            "choice_slow_penalty": ["choice_slow_penalty"],
        }

    def test_a_plain_row_owns_itself(self):
        fields = schema_from_model(AutoFlipSettings)
        owned = NoteTypePanel(fields, {}, {}).owned_keys()
        assert owned["mode"] == ["mode"]
        assert len(owned) == 3  # only the rows a note type may have its own of


class TestValues:
    def test_the_note_types_values_over_the_features(self):
        values = _typed({"threshold": 0.9, "show_stats": False}).values()
        assert values["threshold"] == 0.9
        # A key the feature does not store reads the field's default.
        assert values["high_threshold"] == 0.0
        # Not a note type's own: what the feature has stays, whatever the override says.
        assert "show_stats" not in values

    def test_a_shared_row_shows_the_features_value(self):
        fields = {f["key"]: f for f in _flip_payload({"mode": "semi_auto"})["fields"]}
        assert fields["mode"]["value"] == "semi_auto"
        assert fields["wait_for_audio"]["overridable"] is False

    def test_the_payload_marks_the_rows_that_differ(self):
        payload = _typed({"threshold": 0.9}).payload(
            plugin_id="answer_grading",
            name="Answer Grading",
            note_type={"id": "42", "card": "a", "name": "Basic", "label": "Basic › a"},
            stored=True,
        )
        assert payload["changed"] == ["threshold"]
        assert payload["defaults"]["threshold"] == 0.7
        assert payload["noteType"]["label"] == "Basic › a"
        assert payload["stored"] is True
        assert [f["key"] for f in payload["fields"] if f["overridable"]] == [
            "threshold",
            "choice_hard_from",
            "choice_slow_seconds",
            "choice_slow_penalty",
        ]


class TestFull:
    def test_every_flagged_key_is_kept_posted_else_shown(self):
        full = _typed({"high_threshold": 0.95}).full(
            {"threshold": 0.9, "show_stats": 1}
        )
        keys = {
            "threshold",
            "again_threshold",
            "high_threshold",
            "again_ease",
            "fail_ease",
            "pass_ease",
            "high_ease",
            "choice_hard_from",
            "choice_good_from",
            "choice_slow_seconds",
            "choice_slow_penalty",
        }
        assert set(full) == keys
        assert full["threshold"] == 0.9 and full["high_threshold"] == 0.95
        assert full["pass_ease"] == "good"

    def test_with_nothing_posted_it_pins_the_defaults(self):
        panel = _typed()
        assert panel.full({}) == {key: panel.values()[key] for key in panel.full({})}
        assert panel.changed_rows(panel.full({})) == []


class TestChangedRows:
    def test_rows_differing_from_the_default_within_a_rounding_error(self):
        panel = _typed()
        assert panel.changed_rows({"threshold": 0.7 + 1e-12}) == []
        assert panel.changed_rows({"high_threshold": 1.0}) == ["threshold"]
        assert panel.changed_rows({"choice_good_from": 0.1}) == ["choice_hard_from"]

    def test_by_default_what_the_form_shows(self):
        assert _typed({"choice_slow_seconds": 3.0}).changed_rows() == [
            "choice_slow_seconds"
        ]
