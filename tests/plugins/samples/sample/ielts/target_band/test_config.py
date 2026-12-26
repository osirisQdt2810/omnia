"""Target Band's settings: one band for the four skills, or a skill's own."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.ielts.target_band.config import (
    BANDS,
    TargetBandNoteType,
    TargetBandSettings,
)


class TestWhichBand:
    @pytest.mark.parametrize(
        ("target", "own", "band"),
        [
            ("7.5", "", 7.5),
            ("6.5", "", 6.5),
            ("6.5", "7", 7.0),
            ("6.5", "eleven", 6.5),
            ("eleven", "", 7.5),
        ],
    )
    def test_a_skills_own_then_the_shared_one_then_todays(self, target, own, band):
        settings = TargetBandSettings(target=target)

        assert settings.band_for(TargetBandNoteType(band=own)) == band

    def test_nothing_stored_is_as_it_was(self):
        assert TargetBandSettings().band_for(TargetBandNoteType()) == 7.5

    def test_they_are_the_half_bands_a_card_can_tell_apart(self):
        assert [float(band) for band in BANDS] == [5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9]
