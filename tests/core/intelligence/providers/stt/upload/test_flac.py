"""``FlacEncoder``: lossless, valid frames (CRCs, STREAMINFO), smaller than the PCM."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import pytest

from omnia.core.intelligence.providers.stt.upload.flac import (
    BLOCK,
    FlacEncoder,
    crc8,
    crc16,
)
from tests.core.intelligence.providers.stt.upload.flac_reader import read_flac


def _speechlike(count: int, seed: int = 7) -> list[int]:
    noise = random.Random(seed)
    return [
        int(
            8000
            * math.sin(2 * math.pi * 220 * i / 16000)
            * math.sin(math.pi * i / count)
            + noise.randint(-200, 200)
        )
        for i in range(count)
    ]


class TestFlacEncoder:
    @pytest.mark.parametrize("count", [1, 5, 4095, 4096, 4097, 3 * BLOCK + 17])
    def test_every_sample_comes_back(self, count):
        samples = _speechlike(count)

        rate, total, decoded = read_flac(FlacEncoder(16000).encode(samples))

        assert (rate, total) == (16000, count)
        assert decoded == samples

    def test_the_extremes_and_silence_come_back(self):
        samples = [32767, -32768] * 300 + [0] * 5000 + [-32768, 32767, 0, 1, -1]

        assert read_flac(FlacEncoder(44100).encode(samples))[2] == samples

    def test_noise_too_loud_to_predict_is_stored_verbatim_and_still_comes_back(self):
        noise = random.Random(3)
        samples = [noise.randint(-32768, 32767) for _ in range(2000)]

        data = FlacEncoder(16000).encode(samples)

        assert read_flac(data)[2] == samples
        assert len(data) <= 42 + 2 * len(samples) + 32  # never much over the raw PCM

    def test_speech_takes_about_half_the_bytes_of_its_pcm(self):
        samples = _speechlike(32000)

        assert len(FlacEncoder(16000).encode(samples)) < 0.7 * 2 * len(samples)

    def test_a_rate_flac_cannot_hold_is_refused(self):
        with pytest.raises(ValueError):
            FlacEncoder(0)


class TestCrc:
    def test_crc8_and_crc16_match_the_format_s_check_values(self):
        # The "123456789" check values of CRC-8 (poly 0x07) and CRC-16/BUYPASS (poly 0x8005).
        assert crc8(b"123456789") == 0xF4
        assert crc16(b"123456789") == 0xFEE8


class TestTheReaderAgainstARealEncoder:
    """The reader every test above trusts, pinned to an independent implementation: a stream
    the ``flac`` tool wrote (fixed predictors, three frames, the last one short) reads back as
    the samples the same tool decoded from it (``reference.json`` says how both were made).
    """

    def test_a_stream_the_flac_tool_wrote_reads_as_it_decoded_it(self):
        here = Path(__file__)
        reference = json.loads(here.with_name("reference.json").read_text("utf-8"))

        rate, total, samples = read_flac(here.with_name("reference.flac").read_bytes())

        assert (rate, total) == (reference["rate"], len(reference["samples"]))
        assert samples == reference["samples"]
