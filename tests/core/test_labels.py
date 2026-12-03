"""Words several parts of Omnia say, defined once (``core/labels.py``)."""

from __future__ import annotations

from omnia.core.labels import AI_SETTINGS_WINDOW, LEGACY_FIELD_NOTE


class TestSharedLabels:
    def test_the_window_name_is_a_pair(self):
        assert (AI_SETTINGS_WINDOW, AI_SETTINGS_WINDOW.vi) == (
            "AI settings",
            "Cài đặt AI",
        )

    def test_the_older_settings_note_names_the_window_in_both_languages(self):
        assert "AI settings → Per feature" in LEGACY_FIELD_NOTE
        assert "Cài đặt AI → Theo tính năng" in LEGACY_FIELD_NOTE.vi
