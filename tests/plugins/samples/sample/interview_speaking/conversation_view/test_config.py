"""Tests for ``thread_view/config``: the settings models and their shipped defaults."""

from __future__ import annotations

from tests.conftest import REPO_ROOT

try:  # stdlib on Python 3.11+; the vendored tomli covers 3.10 (same fallback as loader.py)
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 only
    import tomli as tomllib  # type: ignore[no-redef]


from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.schema import schema_from_model
from omnia.plugins.samples.sample.interview_speaking.conversation_view.config import (
    ConversationViewNoteType,
    ConversationViewSettings,
)


class _ConversationViewSettingsBeforeEntries(PersistedModel):
    """``ConversationViewSettings`` as the last plugin build declared it (frozen)."""

    thread_prefix: str = "thread::"
    step_prefix: str = "thread-step::"
    part_prefix: str = "thread-part::"
    question_field: str = "Prompt"
    answer_field: str = "Answer"
    fallback_field: str = "Back"
    position: str = "card_slot"
    show_later_turns: bool = False


class TestConversationViewSettings:
    def test_the_defaults(self):
        settings = ConversationViewSettings()
        assert (settings.position, settings.show_later_turns) == ("card_slot", True)
        assert settings.hide_unreached_answers is False
        assert (settings.question_field, settings.answer_field) == ("Prompt", "Answer")

    def test_it_offers_the_cards_slot_then_the_corners(self):
        field = ConversationViewSettings.__fields__["position"]
        assert field.field_info.extra["choices"] == (
            "card_slot",
            "top_right",
            "top_left",
            "bottom_right",
            "bottom_left",
        )
        assert set(field.field_info.extra["choice_labels"]) == set(
            field.field_info.extra["choices"]
        )

    def test_a_corner_an_earlier_build_stored_is_kept(self):
        assert ConversationViewSettings.parse_obj(
            {"position": "top_left"}
        ).position == ("top_left")

    def test_a_key_from_a_newer_build_is_kept(self):
        # ADR-010: the section syncs; a key this build does not know must round-trip.
        settings = ConversationViewSettings.parse_obj(
            {"future": 1, "position": "middle"}
        )
        assert settings.dict()["future"] == 1

    def test_the_example_config_mirrors_the_model_defaults(self):
        example = REPO_ROOT / "config/features.example.toml"
        section = tomllib.loads(example.read_text(encoding="utf-8"))["thread_view"]
        assert section == ConversationViewSettings().dict()

    def test_a_section_written_with_entries_parses_on_an_older_omnia(self):
        # ADR-010: a device still on the plugin reads [thread_view] with the flat model it has
        # (frozen below). The map is an extra key it keeps; its own flat keys read as before.
        section = {
            "question_field": "Front",
            "note_types": {
                "Basic": {"enabled": True, "question_field": "Front"},
                "x": 1,
            },
        }
        settings = _ConversationViewSettingsBeforeEntries.parse_obj(section)
        assert settings.question_field == "Front"
        assert settings.dict()["note_types"] == section["note_types"]
        assert (
            ConversationViewSettings.parse_obj(section).note_types
            == section["note_types"]
        )


class TestConversationViewNoteType:
    def test_an_entry_is_off_until_switched_on_and_reads_the_old_defaults(self):
        entry = ConversationViewNoteType()
        assert entry.enabled is False
        assert (entry.question_field, entry.answer_field, entry.fallback_field) == (
            "Prompt",
            "Answer",
            "Back",
        )

    def test_its_field_names_are_picked_from_the_note_types_fields(self):
        kinds = {f.key: f.kind for f in schema_from_model(ConversationViewNoteType)}
        assert kinds == {
            "enabled": "bool",
            "question_field": "note_field",
            "answer_field": "note_field",
            "fallback_field": "note_field",
            "follow_ups_field": "note_field",
            "key_phrases_field": "note_field",
            "mock_field": "note_field",
            "rubric_field": "note_field",
        }

    def test_a_key_from_a_newer_build_is_kept(self):
        assert ConversationViewNoteType.parse_obj({"future": 1}).dict()["future"] == 1
