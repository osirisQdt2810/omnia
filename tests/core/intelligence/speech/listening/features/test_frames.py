"""Chunks cut into whole frames; a frame's samples as one channel of floats."""

from __future__ import annotations

from array import array

import pytest

from omnia.core.intelligence.speech.audio.pcm_format import UINT8, PcmFormat
from omnia.core.intelligence.speech.listening.features import FRAME_MS, PcmFrames
from tests.core.intelligence.speech.listening.synthetic import MONO_16K, tone


class TestCutting:
    def test_chunks_that_do_not_line_up_still_give_whole_frames(self):
        frames = PcmFrames(MONO_16K)
        audio = tone(100, -20.0)

        cut = [
            f
            for at in range(0, len(audio), 777)
            for f in frames.feed(audio[at : at + 777])
        ]

        assert len(cut) == 100 // FRAME_MS
        assert all(len(frame) == MONO_16K.bytes_for(FRAME_MS) for frame in cut)
        assert b"".join(cut) == audio


class TestMono:
    def test_stereo_is_averaged_and_scaled_to_full_scale(self):
        frames = PcmFrames(PcmFormat(16000, 2))
        frame = array("h", [16384, 0] * 4).tobytes()

        assert frames.mono(frame) == pytest.approx([0.25] * 4)

    def test_unsigned_eight_bit_is_centred(self):
        frames = PcmFrames(PcmFormat(8000, 1, UINT8))

        assert frames.mono(bytes([128, 192, 64])) == pytest.approx([0.0, 0.5, -0.5])
