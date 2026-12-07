"""Words several parts of Omnia say, defined once (``core/language/i18n/text.py``)."""

from __future__ import annotations

from omnia.core.language.i18n.text import LEGACY_FIELD_NOTE


class TestSharedLabels:
    def test_the_older_settings_note_points_at_the_model_row_in_both_languages(
        self,
    ):
        assert "model row" in LEGACY_FIELD_NOTE
        assert "dòng model" in LEGACY_FIELD_NOTE.vi
