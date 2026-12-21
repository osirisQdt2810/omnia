"""The settings-form descriptors refuse a declaration they could not draw or save."""

from __future__ import annotations

import pytest

from omnia.core.components.config.fields import FIELD_KINDS, ConfigField


class TestItemSources:
    def test_it_is_a_kind(self):
        assert "item_sources" in FIELD_KINDS

    def test_it_keeps_its_rules_folder(self):
        field = ConfigField("k", "K", "item_sources", rules_folder="voice_answer")

        assert field.rules_folder == "voice_answer"

    @pytest.mark.parametrize("folder", ["", "Voice", "1st", "../up", "a/b", "a-b"])
    def test_one_without_a_plain_rules_folder_is_refused(self, folder):
        with pytest.raises(ValueError, match="rules_folder"):
            ConfigField("k", "K", "item_sources", rules_folder=folder)

    def test_another_kind_needs_no_rules_folder(self):
        assert ConfigField("k", "K", "text").rules_folder == ""
