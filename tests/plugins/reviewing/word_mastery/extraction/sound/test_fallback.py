"""What plays when no clip is an item's: a spoken copy, kept under a stable name, or nothing."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.extraction.sound import (
    SILENT,
    SoundFallback,
)


class TestTheFallback:
    def test_speaking_is_the_default(self):
        assert SoundFallback.of(None).speaks and not SoundFallback.of(SILENT).speaks

    def test_the_name_is_stable_and_starts_with_an_underscore(self):
        stem = SoundFallback.stem("rally", "en")
        assert stem == SoundFallback.stem("rally", "en") and stem.startswith("_")
        assert stem != SoundFallback.stem("rally", "vi")
