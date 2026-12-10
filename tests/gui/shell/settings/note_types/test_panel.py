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
        note_type={"id": "42", "name": "Basic"},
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
            note_type={"id": "42", "name": "Basic"},
            stored=True,
        )
        assert payload["changed"] == ["threshold"]
        assert payload["defaults"]["threshold"] == 0.7
        assert payload["noteType"] == {"id": "42", "name": "Basic"}
        assert payload["stored"] is True
        assert [f["key"] for f in payload["fields"] if f["overridable"]] == [
            "threshold",
            "choice_hard_from",
            "choice_slow_seconds",
            "choice_slow_penalty",
        ]


class TestDiff:
    def test_equal_values_are_dropped_within_a_rounding_error(self):
        diff = _typed().diff(
            {"threshold": 0.7 + 1e-12, "high_threshold": 1.0, "pass_ease": "good"}
        )
        assert diff == {"high_threshold": 1.0}

    def test_keys_the_form_does_not_draw_are_dropped(self):
        assert _typed().diff({"show_stats": False, "x": 1}) == {}
