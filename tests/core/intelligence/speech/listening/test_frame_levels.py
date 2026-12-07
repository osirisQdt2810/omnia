"""Raw PCM in, one dBFS level per 20 ms frame out, whatever the device's format."""

from __future__ import annotations

import struct

import pytest

from omnia.core.intelligence.speech.audio.pcm_format import (
    FLOAT32,
    INT32,
    UINT8,
    PcmFormat,
)
from omnia.core.intelligence.speech.listening.frame_levels import (
    SILENCE_DB,
    FrameLevels,
)
from tests.core.intelligence.speech.listening.synthetic import MONO_16K, noise, tone


class TestTheLevel:
    def test_a_tone_reads_at_its_rms_level(self):
        (level,) = FrameLevels(MONO_16K).feed(tone(20, -20.0))

        assert level == pytest.approx(-20.0, abs=0.3)

    def test_room_noise_reads_at_its_level(self):
        levels = FrameLevels(MONO_16K).feed(noise(200, -55.0))

        assert sum(levels) / len(levels) == pytest.approx(-55.0, abs=1.0)

    def test_digital_silence_has_a_floor_not_a_crash(self):
        (level,) = FrameLevels(MONO_16K).feed(bytes(MONO_16K.bytes_for(20)))

        assert level == SILENCE_DB

    def test_stereo_at_48k_reads_the_same(self):
        pcm = PcmFormat(48000, 2)

        (level,) = FrameLevels(pcm).feed(tone(20, -30.0, pcm=pcm))

        assert level == pytest.approx(-30.0, abs=0.3)

    def test_float_samples_are_full_scale_at_one(self):
        pcm = PcmFormat(16000, 1, FLOAT32)
        half = struct.pack("<320f", *([0.5, -0.5] * 160))

        (level,) = FrameLevels(pcm).feed(half)

        assert level == pytest.approx(-6.02, abs=0.05)

    def test_32_bit_integers_are_read_as_four_bytes_everywhere(self):
        pcm = PcmFormat(16000, 1, INT32)
        full = struct.pack("<320i", *([2**31 - 1, -(2**31)] * 160))

        (level,) = FrameLevels(pcm).feed(full)

        assert level == pytest.approx(0.0, abs=0.01)

    def test_unsigned_8_bit_is_centred_on_128(self):
        pcm = PcmFormat(16000, 1, UINT8)

        (level,) = FrameLevels(pcm).feed(bytes([128]) * 320)

        assert level == SILENCE_DB


class TestTheFraming:
    def test_a_chunk_shorter_than_a_frame_waits_for_the_rest(self):
        levels = FrameLevels(MONO_16K)
        audio = tone(20, -20.0)

        assert levels.feed(audio[:100]) == []
        assert len(levels.feed(audio[100:])) == 1

    def test_one_chunk_gives_every_frame_it_completes(self):
        assert len(FrameLevels(MONO_16K).feed(tone(110, -20.0))) == 5
