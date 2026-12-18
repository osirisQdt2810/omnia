"""Each frame read as the listen asks: the level always, as the energy detector reads it."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.features import FrameLevels, FrameReader
from tests.core.intelligence.speech.listening.synthetic import (
    MONO_16K,
    noise,
    tone,
    voice,
)


class TestTheReader:
    def test_its_levels_are_exactly_the_frame_levels(self):
        audio = noise(300, -60.0) + tone(500, -22.0)

        read = [f.level_db for f in FrameReader(MONO_16K).feed(audio)]

        assert read == FrameLevels(MONO_16K).feed(audio)

    def test_levels_only_unless_more_is_asked(self):
        (frame,) = FrameReader(MONO_16K).feed(tone(20, -20.0))

        assert frame.shape is None and frame.samples == ()

    def test_the_spectrum_and_the_samples_when_asked(self):
        reader = FrameReader(MONO_16K, spectrum=True, samples=True)

        (frame,) = reader.feed(voice(20, -22.0))

        assert frame.shape is not None and frame.shape.voice_ratio > 0.5
        assert len(frame.samples) == 320 and frame.sample_rate == 16000
