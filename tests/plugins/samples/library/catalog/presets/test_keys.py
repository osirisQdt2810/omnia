"""The keys a sample may preset are each feature's own (ADR-019, ADR-027).

The library restates them instead of importing the features, so each list is pinned here
against the feature's settings model, read through the component registry: a field a feature
makes per note type, or stops making so, fails this test until it is restated.
"""

from __future__ import annotations

import pytest

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.registry import get_registered
from omnia.plugins.samples.library.catalog.presets import FIELD_KEYS, PRESET_KEYS
from omnia.plugins.samples.library.catalog.presets.keys import (
    ITEM_SOURCES,
    NOTE_FIELD,
    NOTE_FIELDS,
    TEMPLATE_BLOCKS,
)

#: The features a sample may preset (ADR-129).
_SECTIONS = ("answer_grading", "audio_speed", "auto_flip", "voice_answer")


def _model(section: str):
    import omnia.plugins  # noqa: F401  (registers every feature)

    return get_registered()[section].config_model


class TestThePresetKeys:
    def test_the_presets_cover_these_features(self):
        assert sorted(PRESET_KEYS) == list(_SECTIONS)

    @pytest.mark.parametrize("section", _SECTIONS)
    def test_preset_keys_pinned(self, section):
        assert PRESET_KEYS[section] == NoteTypeSettings.overridable_keys(
            _model(section)
        )

    @pytest.mark.parametrize("section", _SECTIONS)
    def test_the_keys_that_name_fields_are_pinned_too(self, section):
        kinds = (NOTE_FIELD, NOTE_FIELDS, ITEM_SOURCES, TEMPLATE_BLOCKS)
        own = {
            name: field.field_info.extra.get("renders_as")
            for name, field in _model(section).__fields__.items()
            if name in PRESET_KEYS[section]
            and field.field_info.extra.get("renders_as") in kinds
        }

        restated = {k: v for k, v in FIELD_KEYS.items() if k in PRESET_KEYS[section]}
        assert restated == own

    def test_every_key_that_names_fields_is_a_preset_key(self):
        presettable = set().union(*PRESET_KEYS.values())

        assert set(FIELD_KEYS) <= presettable
