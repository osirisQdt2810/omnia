"""One live turn's audio: the utterance opens with the first chunk at the device's rate, every
chunk is downmixed, kept and fed, and what was kept is a WAV."""

from __future__ import annotations

import io
import struct
import wave

from omnia.core.intelligence.speech.audio import PcmFormat
from omnia.core.intelligence.speech.listening.pipelines.streaming_dictation import (
    LiveCapture,
)


class _Live:
    def __init__(self) -> None:
        self.fed = b""

    def feed(self, pcm16: bytes) -> None:
        self.fed += pcm16


def test_the_first_chunk_opens_the_utterance_and_every_chunk_is_fed_and_kept():
    live, opened = _Live(), []
    capture = LiveCapture(live, lambda provider, rate: opened.append((provider, rate)))
    mono = PcmFormat(16000, 1)

    capture.take(struct.pack("<4h", 1, 2, 3, 4), mono)
    capture.take(struct.pack("<2h", 5, 6), mono)

    assert opened == [(live, 16000)]
    assert live.fed == struct.pack("<6h", 1, 2, 3, 4, 5, 6)
    with wave.open(io.BytesIO(capture.wav())) as clip:
        assert (clip.getframerate(), clip.getnchannels(), clip.getnframes()) == (
            16000,
            1,
            6,
        )
    assert capture.seconds == 6 / 16000


def test_a_dropped_live_keeps_the_audio_and_stops_feeding():
    live = _Live()
    capture = LiveCapture(live, lambda provider, rate: None)
    capture.take(struct.pack("<2h", 1, 2), PcmFormat(8000, 1))
    capture.drop_live()
    capture.take(struct.pack("<2h", 3, 4), PcmFormat(8000, 1))
    assert live.fed == struct.pack("<2h", 1, 2) and capture.seconds == 4 / 8000


def test_no_audio_is_no_wav():
    assert LiveCapture(None, lambda provider, rate: None).wav() == b""


def test_nothing_is_opened_or_fed_once_closed():
    live, opened = _Live(), []
    capture = LiveCapture(live, lambda provider, rate: opened.append(rate))
    capture.close()
    capture.take(struct.pack("<2h", 1, 2), PcmFormat(16000, 1))
    assert opened == [] and live.fed == b"" and capture.wav() == b""
