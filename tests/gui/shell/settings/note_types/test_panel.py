"""The feature's form edited for one note type: its rows, values and what is stored."""

from __future__ import annotations

import omnia.plugins  # noqa: F401 — registers plugins so config_model resolves
from omnia.core.components.config.schema import schema_from_model
from omnia.gui.shell.settings.form import panel_payload
from omnia.gui.shell.settings.note_types import NoteTypePanel
from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings
from omnia.plugins.reviewing.audio_speed.config import AudioSpeedSettings
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings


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
            "wait_for_audio",
            "show_timer",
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
            "case_sensitive": ["case_sensitive"],
            "choice_hard_from": ["choice_hard_from", "choice_good_from"],
            "choice_slow_seconds": ["choice_slow_seconds"],
            "choice_slow_penalty": ["choice_slow_penalty"],
        }

    def test_a_plain_row_owns_itself(self):
        fields = schema_from_model(AudioSpeedSettings)
        owned = NoteTypePanel(fields, {}, {}).owned_keys()
        assert owned["rate"] == ["rate"]
        assert len(owned) == 7  # only the rows a note type may have its own of


class TestValues:
    def test_the_note_types_values_over_the_features(self):
        values = _typed({"threshold": 0.9, "show_stats": False}).values()
        assert values["threshold"] == 0.9
        # A key the feature does not store reads the field's default.
        assert values["high_threshold"] == 0.0
        # Not a note type's own: what the feature has stays, whatever the override says.
        assert "show_stats" not in values

    def test_a_shared_row_shows_the_features_value(self):
        typed = _typed({"threshold": 0.9}).payload(
            plugin_id="answer_grading",
            name="Answer Grading",
            note_type={"id": "42", "card": "", "name": "Basic", "label": "Basic"},
            stored=True,
        )
        fields = {f["key"]: f for f in typed["fields"]}
        assert fields["threshold"]["value"] == 0.9
        assert fields["show_stats"]["overridable"] is False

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
            "case_sensitive",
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
            "case_sensitive",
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


class TestAModelOfItsOwn:
    """A model choice a note type may have its own of (ADR-115): one row, three values, drawn
    in the place of the shared row it stands in for."""

    @staticmethod
    def _voice(override=None) -> NoteTypePanel:
        fields = schema_from_model(VoiceAnswerSettings)
        return NoteTypePanel(fields, {"scoring_model": "whisper-base"}, override or {})

    def test_the_row_owns_its_provider_and_mode(self):
        owned = self._voice().owned_keys()
        assert owned["own_scoring_model"] == [
            "own_scoring_model",
            "own_scoring_provider",
            "own_scoring_mode",
        ]

    def test_every_model_of_voice_answer_can_be_the_note_types_own(self):
        rows = [f for f in schema_from_model(VoiceAnswerSettings) if f.model_kind]
        own = {f.stands_in_for for f in rows if f.per_note_type}

        assert {f.key for f in rows if not f.per_note_type} <= own

    def test_a_full_copy_keeps_every_half_and_blank_follows_the_shared(self):
        full = self._voice().full({})
        assert {k: full[k] for k in full if k.startswith("own_s")} == {
            "own_speech_model": "",
            "own_speech_provider": "",
            "own_speech_mode": "",
            "own_sound_model": "",
            "own_sound_provider": "",
            "own_sound_mode": "",
            "own_sound_voice": "",
            "own_scoring_model": "",
            "own_scoring_provider": "",
            "own_scoring_mode": "",
            "own_sounds_scoring_model": "",
            "own_sounds_scoring_provider": "",
            "own_sounds_scoring_mode": "",
        }
        posted = {"own_scoring_provider": "custom:gpu", "own_scoring_model": "large-v3"}
        full = self._voice().full(posted)
        assert (full["own_scoring_provider"], full["own_scoring_model"]) == (
            "custom:gpu",
            "large-v3",
        )

    def test_a_voice_alone_changed_marks_its_row(self):
        own = {
            "own_sound_provider": "edge_tts",
            "own_sound_voice": "en-GB-HollieNeural",
        }
        panel = self._voice(own)

        assert panel.changed_rows() == ["own_sound_model"]
        assert panel.full(own)["own_sound_voice"] == "en-GB-HollieNeural"

    def test_the_shared_sound_is_said_with_its_voice(self):
        rows = [
            {
                "key": "ai_presets.tts",
                "control": "ai_model",
                "value": {"provider": "edge_tts", "model": "edge", "voice": "Aria"},
                "sources": {
                    "providers": [
                        {
                            "id": "edge_tts",
                            "label": "Edge TTS",
                            "voices": [{"value": "Aria", "label": "English · Aria"}],
                        }
                    ]
                },
            },
            {"key": "own_sound_model", "sources": {}},
        ]
        (row,) = self._voice().stand_in(rows)

        assert row["sources"]["inherit"]["label"] == (
            "Same as every note type — Edge TTS · edge · English · Aria"
        )

    def test_a_scope_with_its_own_provider_differs_from_the_default(self):
        panel = self._voice({"own_speech_provider": "custom:home"})
        assert "own_speech_model" in panel.changed_rows()

    def test_it_stands_in_for_the_shared_row_saying_what_that_uses(self):
        rows = [
            {"key": "ignore_speech_case", "section": "Listening"},
            {
                "key": "ai_presets.stt",
                "control": "ai_model",
                "section": "Listening",
                "value": {"provider": "custom:home", "model": "whisper-base"},
                "sources": {"providers": [{"id": "custom:home", "label": "My Mac"}]},
            },
            {"key": "scoring_model", "control": "model_source", "provider": ""},
            {"key": "own_speech_model", "section": "", "sources": {}},
            {"key": "own_scoring_model", "section": "", "sources": {"inherit": {}}},
        ]
        placed = self._voice().stand_in(rows)
        assert [row["key"] for row in placed] == [
            "ignore_speech_case",
            "own_speech_model",
            "own_scoring_model",
        ]
        assert placed[1]["section"] == "Listening"
        assert placed[1]["sources"]["inherit"]["label"] == (
            "Same as every note type — My Mac · whisper-base"
        )
        assert placed[2]["sources"]["inherit"]["label"] == (
            "Same as every note type (none chosen)"
        )


def test_the_feature_s_own_page_draws_no_stand_in():
    keys = [
        row["key"]
        for row in panel_payload(
            plugin_id="voice_answer",
            name="Voice Answer",
            fields=VoiceAnswerPlugin().config_schema(),
            values={},
        )["fields"]
    ]
    assert "scoring_model" in keys
    assert "own_scoring_model" not in keys and "own_speech_model" not in keys


class TestATickBoxOnASwitchsRow:
    """``companion``: the tick box is the switch's row's to reset and to mark (TODO 77)."""

    def test_the_switchs_row_owns_its_tick_box(self):
        owned = NoteTypePanel(
            schema_from_model(VoiceAnswerSettings), {}, {}
        ).owned_keys()

        assert owned["say_again_when_wrong"] == [
            "say_again_when_wrong",
            "say_again_overlap",
        ]
        assert "say_again_overlap" not in owned

    def test_a_ticked_box_alone_marks_its_row_changed(self):
        panel = NoteTypePanel(
            schema_from_model(VoiceAnswerSettings), {}, {"say_again_overlap": False}
        )

        assert panel.changed_rows() == ["say_again_when_wrong"]
