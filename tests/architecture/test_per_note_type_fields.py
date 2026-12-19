"""The fields a note type may have its own of (ADR-090), checked on every registered model.

``Field(..., per_note_type=True)`` offers a field on a feature's pane in note-type mode, and the
feature promises to read it per card. A track of cutoffs is one decision, so it is offered whole
or not at all; a field read once at enable (a shortcut), a note-type map (already per note type)
or a complex field cannot be. The override map's own key belongs to no model: it rides in the
section as an extra (ADR-010). Memory Stages keeps its per-note-type settings on its own page
(``own_note_type_page``), so its model flags nothing. Voice Answer flags its whole per-card block
(fields, recording, checks, grading, spoken score); its shortcuts and button stay global.

A model choice may be a note type's own since ADR-115 (it superseded ADR-090's "no model per
note type"), in one shape only: a ``scoped_only`` row standing in for the feature-wide choice
(``stands_in_for``), whose blank uses that choice, and flagged whole (its provider and mode with
it). So a note type that never picks one copies nothing, and the provider list stays global.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, Field

from omnia.core.components.config.fields import Band, Bands
from omnia.core.components.config.note_types import OVERRIDES_KEY, NoteTypeSettings
from omnia.core.components.config.schema import schema_from_model
from omnia.core.registry import get_registered

#: Kinds that cannot differ per note type: read once at enable, or per note type already.
_NEVER = ("shortcut", "note_type_map")


def _models() -> list[tuple[str, type[BaseModel]]]:
    return [
        (component_id, cls.config_model)
        for component_id, cls in get_registered().items()
        if cls.config_model is not None
    ]


@pytest.fixture(scope="module", params=_models(), ids=lambda pair: pair[0])
def model(request) -> type[BaseModel]:
    return request.param[1]


def _partial_tracks(model: type[BaseModel]) -> dict[str, list[str]]:
    """Each track some of whose fields are flagged but not all: its lead, and the unflagged.

    Any member counts, the lead or not: a non-lead cutoff or a band toggle flagged alone splits
    the track as surely as a flagged lead without its members.
    """
    flagged = NoteTypeSettings.overridable_keys(model)
    partial: dict[str, list[str]] = {}
    for field in schema_from_model(model):
        if field.bands is None:
            continue
        members = {
            field.key,
            *field.bands.cutoffs,
            *(band.key for band in field.bands.bands if band.key),
        }
        if members & flagged and not members <= flagged:
            partial[field.key] = sorted(members - flagged)
    return partial


class TestPerNoteTypeFields:
    def test_a_track_is_offered_whole_or_not_at_all(self, model):
        assert _partial_tracks(model) == {}

    def test_no_field_read_once_or_already_per_note_type_is_flagged(self, model):
        drawn = {field.key: field for field in schema_from_model(model)}
        halves = _model_halves(drawn.values())
        for key in NoteTypeSettings.overridable_keys(model) - halves.keys():
            assert key in drawn, f"{key} is complex or not drawn by the form"
            assert drawn[key].kind not in _NEVER, f"{key} is a {drawn[key].kind}"

    def test_a_model_choice_is_a_stand_in_flagged_whole(self, model):
        flagged = NoteTypeSettings.overridable_keys(model)
        for field in schema_from_model(model):
            if field.kind != "model_source" or not field.per_note_type:
                continue
            assert (
                field.scoped_only
            ), f"{field.key}: a model is per note type only scoped"
            assert field.stands_in_for, f"{field.key} stands in for no shared choice"
            assert (
                field.offers_default
            ), f"{field.key}: blank must use the shared choice"
            whole = {field.provider_key, field.mode_key} - {""}
            assert whole <= flagged, f"{field.key} is flagged without {whole - flagged}"

    def test_no_model_declares_the_override_map(self, model):
        assert OVERRIDES_KEY not in model.__fields__


def _model_halves(fields) -> dict[str, str]:
    """Each flagged model choice's provider and mode key, to its model's key."""
    return {
        half: field.key
        for field in fields
        if field.kind == "model_source" and field.per_note_type
        for half in (field.provider_key, field.mode_key)
        if half
    }


_TRACK = Bands(
    title="Track",
    cutoffs=("low", "high"),
    bands=(Band("", "Below"), Band("mid", "Mid", "on"), Band("", "Above")),
)


def _track_model(*flagged: str) -> type[BaseModel]:
    """A model with one two-cutoff track (lead ``low``) whose ``flagged`` fields are flagged."""

    class Model(BaseModel):
        low: float = Field(
            0.3, ge=0.0, le=1.0, bands=_TRACK, per_note_type="low" in flagged
        )
        high: float = Field(0.7, ge=0.0, le=1.0, per_note_type="high" in flagged)
        mid: str = Field("on", per_note_type="mid" in flagged)

    return Model


class TestTheTrackCheck:
    """The check itself: a track split anywhere fails it, not only at its lead."""

    @pytest.mark.parametrize(
        ("flagged", "unflagged"),
        [
            (("low",), ["high", "mid"]),
            (("high",), ["low", "mid"]),
            (("mid",), ["high", "low"]),
            (("high", "mid"), ["low"]),
        ],
    )
    def test_any_member_flagged_alone_fails(self, flagged, unflagged):
        assert _partial_tracks(_track_model(*flagged)) == {"low": unflagged}

    @pytest.mark.parametrize("flagged", [(), ("low", "high", "mid")])
    def test_none_or_all_passes(self, flagged):
        assert _partial_tracks(_track_model(*flagged)) == {}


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
            "answer_grading",
            "voice_answer",
        }
