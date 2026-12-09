"""The fields a note type may have its own of (ADR-090), checked on every registered model.

``Field(..., per_note_type=True)`` offers a field on a feature's pane in note-type mode, and the
feature promises to read it per card. A track of cutoffs is one decision, so it is offered whole
or not at all; a field read once at enable (a shortcut, a model), a note-type map (already per
note type) or a complex field cannot be. The override map's own key belongs to no model: it rides
in the section as an extra (ADR-010). Memory Stages keeps its per-note-type settings on its own
page (``own_note_type_page``), so its model flags nothing.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeSettings
from omnia.core.components.config.schema import schema_from_model
from omnia.core.registry import get_registered

#: Kinds that cannot differ per note type: read once at enable, or per note type already.
_NEVER = ("shortcut", "model_source", "note_type_map")


def _models() -> list[tuple[str, type[BaseModel]]]:
    return [
        (component_id, cls.config_model)
        for component_id, cls in get_registered().items()
        if cls.config_model is not None
    ]


@pytest.fixture(scope="module", params=_models(), ids=lambda pair: pair[0])
def model(request) -> type[BaseModel]:
    return request.param[1]


class TestPerNoteTypeFields:
    def test_a_track_is_offered_whole_or_not_at_all(self, model):
        flagged = NoteTypeSettings.overridable_keys(model)
        for field in schema_from_model(model):
            if field.bands is None or field.key not in flagged:
                continue
            members = {
                *field.bands.cutoffs,
                *(band.key for band in field.bands.bands if band.key),
            }
            assert members <= flagged, f"{field.key}: {sorted(members - flagged)}"

    def test_no_field_read_once_or_already_per_note_type_is_flagged(self, model):
        drawn = {field.key: field for field in schema_from_model(model)}
        for key in NoteTypeSettings.overridable_keys(model):
            assert key in drawn, f"{key} is complex or not drawn by the form"
            assert drawn[key].kind not in _NEVER, f"{key} is a {drawn[key].kind}"

    def test_no_model_declares_the_override_map(self, model):
        assert OVERRIDES_KEY not in model.__fields__


class TestOwnPage:
    def test_memory_stages_flags_nothing(self):
        word_mastery = get_registered()["word_mastery"]
        assert word_mastery.config_model is not None
        assert NoteTypeSettings.overridable_keys(word_mastery.config_model) == set()

    def test_the_five_features_flag_their_per_card_settings(self):
        flagged = {
            component_id
            for component_id, model in _models()
            if NoteTypeSettings.overridable_keys(model)
        }
        assert flagged == {
            "audio_speed",
            "auto_flip",
            "overdue_guard",
            "typed_accuracy",
            "voice_answer",
        }
