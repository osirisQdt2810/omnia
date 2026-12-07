"""The shape of raw PCM, and the live input's reading of Qt's format."""

from __future__ import annotations

import types

import pytest

from omnia.core.intelligence.speech.audio.live_input import pcm_format_of
from omnia.core.intelligence.speech.audio.pcm_format import (
    FLOAT32,
    INT16,
    UINT8,
    PcmFormat,
)


class TestPcmFormat:
    def test_its_sizes_follow_the_encoding_and_the_channels(self):
        pcm = PcmFormat(48000, 2, INT16)

        assert (pcm.bytes_per_sample, pcm.bytes_per_frame) == (2, 4)
        assert pcm.bytes_for(20) == 960 * 4

    def test_a_duration_is_whole_instants_and_never_nothing(self):
        assert PcmFormat(8000, 1, UINT8).bytes_for(0) == 1

    @pytest.mark.parametrize(
        "rate, channels, encoding",
        [(0, 1, INT16), (16000, 0, INT16), (16000, 1, "pcm24")],
    )
    def test_a_format_no_device_opens_with_is_refused(self, rate, channels, encoding):
        with pytest.raises(ValueError):
            PcmFormat(rate, channels, encoding)


def _qt_format(name: str, rate: int = 44100, channels: int = 2):
    return types.SimpleNamespace(
        sampleFormat=lambda: types.SimpleNamespace(name=name),
        sampleRate=lambda: rate,
        channelCount=lambda: channels,
    )


class TestQtsFormat:
    def test_each_sample_format_qt_opens_with_has_an_encoding(self):
        assert pcm_format_of(_qt_format("Float")) == PcmFormat(44100, 2, FLOAT32)
        assert pcm_format_of(_qt_format("Int16", 16000, 1)) == PcmFormat(16000, 1)

    def test_an_unknown_one_is_refused_with_a_reason(self):
        with pytest.raises(ValueError, match="unusable format"):
            pcm_format_of(_qt_format("Unknown"))
