"""``Downmix``: a device's chunks as 16-bit little-endian mono at its own rate, a partial frame
carried to the next chunk, every encoding a microphone opens with."""

from __future__ import annotations

import struct

import pytest

from omnia.core.intelligence.speech.audio import Downmix, PcmFormat
from omnia.core.intelligence.speech.audio.pcm_format import FLOAT32, INT32, UINT8


def _mono(data: bytes) -> list[int]:
    return list(struct.unpack(f"<{len(data) // 2}h", data))


def test_mono_16_bit_is_unchanged():
    data = struct.pack("<3h", -5, 0, 32767)
    assert Downmix(PcmFormat(16000, 1)).feed(data) == data


def test_stereo_is_averaged_and_a_partial_frame_waits_for_the_next_chunk():
    downmix = Downmix(PcmFormat(48000, 2))
    data = struct.pack("<4h", 100, 300, -200, 0)

    first = downmix.feed(data[:6])
    second = downmix.feed(data[6:])

    assert _mono(first) == [200] and _mono(second) == [-100]
    assert downmix.sample_rate == 48000


@pytest.mark.parametrize(
    "encoding, packed, expected",
    [
        (FLOAT32, struct.pack("=2f", 0.5, -1.0), [16383, -32767]),
        (INT32, struct.pack("=2i", 65536 * 100, -65536 * 3), [100, -3]),
        (UINT8, bytes([128, 255, 0]), [0, 32512, -32768]),
    ],
)
def test_every_encoding_maps_onto_16_bits(encoding, packed, expected):
    assert _mono(Downmix(PcmFormat(16000, 1, encoding)).feed(packed)) == expected


def test_float_beyond_full_scale_is_clipped():
    assert _mono(
        Downmix(PcmFormat(16000, 1, FLOAT32)).feed(struct.pack("=f", 2.0))
    ) == [32767]
