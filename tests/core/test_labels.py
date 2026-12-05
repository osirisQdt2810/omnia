"""Words several parts of Omnia say, defined once (``core/labels.py``)."""

from __future__ import annotations

from omnia.core.labels import LEGACY_FIELD_NOTE


class TestSharedLabels:
    def test_the_older_settings_note_points_at_the_model_section_in_both_languages(
        self,
    ):
        assert "Model section" in LEGACY_FIELD_NOTE
        assert "mục Model" in LEGACY_FIELD_NOTE.vi
