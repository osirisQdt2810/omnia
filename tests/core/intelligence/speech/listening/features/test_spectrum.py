"""A voice's spectrum is uneven and inside the voice band; a hiss is flat and spread."""

from __future__ import annotations

from omnia.core.intelligence.speech.audio.pcm_format import FLOAT32, PcmFormat
from omnia.core.intelligence.speech.listening.features import (
    SILENT_SHAPE,
    PcmFrames,
    Spectrum,
)
from tests.core.intelligence.speech.listening.synthetic import (
    MONO_16K,
    STEREO_48K_FLOAT,
    noise,
    silence,
    voice,
)


def _shapes(audio: bytes, pcm: PcmFormat = MONO_16K) -> list:
    frames = PcmFrames(pcm)
    spectrum = Spectrum(pcm.sample_rate)
    return [spectrum.shape(frames.mono(frame)) for frame in frames.feed(audio)]


def _mean(values) -> float:
    values = list(values)
    return sum(values) / len(values)


class TestTheShape:
    def test_a_voice_is_uneven_and_inside_the_voice_band(self):
        shapes = _shapes(voice(500, -22.0))

        assert _mean(s.flatness for s in shapes) < 0.1
        assert _mean(s.voice_ratio for s in shapes) > 0.9

    def test_a_hiss_is_flat_and_spread(self):
        shapes = _shapes(noise(1000, -30.0))

        assert _mean(s.flatness for s in shapes) > 0.45
        assert _mean(s.voice_ratio for s in shapes) < 0.55

    def test_the_same_at_a_device_rate_with_two_channels(self):
        speech = _shapes(voice(500, -22.0, pcm=STEREO_48K_FLOAT), STEREO_48K_FLOAT)
        hiss = _shapes(noise(1000, -30.0, pcm=STEREO_48K_FLOAT), STEREO_48K_FLOAT)

        assert _mean(s.flatness for s in speech) < 0.1 < _mean(s.flatness for s in hiss)

    def test_digital_silence_has_nothing_voice_like(self):
        assert set(_shapes(silence(100))) == {SILENT_SHAPE}

    def test_a_short_frame_is_padded_not_refused(self):
        spectrum = Spectrum(PcmFormat(16000, 1, FLOAT32).sample_rate)

        assert spectrum.shape([0.1, -0.1] * 10).flatness <= 1.0
