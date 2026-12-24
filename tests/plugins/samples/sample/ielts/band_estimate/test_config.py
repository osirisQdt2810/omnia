"""Band Estimate's settings: what a stored section reads as."""

from __future__ import annotations

from omnia.plugins.samples.sample import BandEstimateFeature
from omnia.plugins.samples.sample.ielts.band_estimate.config import (
    BandEstimateNoteType,
    BandEstimateSettings,
)


class TestSettings:
    def test_an_empty_section_waits_for_the_button_and_asks_omnias_default(self):
        settings = BandEstimateSettings()
        assert not settings.automatic
        assert (settings.provider, settings.model, settings.mode) == ("", "", "")

    def test_auto_is_automatic_and_a_word_from_another_build_is_the_button(self):
        assert BandEstimateSettings(run="auto").automatic
        assert not BandEstimateSettings(run="someday").automatic

    def test_a_note_type_starts_off(self):
        assert not BandEstimateNoteType().enabled

    def test_the_feature_reads_them(self):
        assert BandEstimateFeature.id == "band_estimate"
        assert BandEstimateFeature.config_model is BandEstimateSettings
        assert BandEstimateFeature.note_type_model is BandEstimateNoteType
