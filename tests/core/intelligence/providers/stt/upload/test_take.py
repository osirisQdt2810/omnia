"""``TakeUpload``: a take sent as mono 16 kHz FLAC without its silence, the reply's timings put
back in the take's own time; anything it cannot read goes as it came."""

from __future__ import annotations

import io
import math
import wave

import pytest

from omnia.core.intelligence.providers.stt.upload.take import FLAC, WAV, TakeUpload
from tests.core.intelligence.providers.stt.upload.flac_reader import read_flac


def _wav(rate: int, channels: int, before: float, speech: float, after: float) -> bytes:
    frames = []
    total = int(rate * (before + speech + after))
    for i in range(total):
        t = i / rate
        value = (
            int(5000 * math.sin(2 * math.pi * 300 * t))
            if before <= t < before + speech
            else 0
        )
        frames.extend([value] * channels)
    out = io.BytesIO()
    with wave.open(out, "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(
            b"".join(v.to_bytes(2, "little", signed=True) for v in frames)
        )
    return out.getvalue()


class TestTakeUpload:
    def test_a_recorded_take_goes_as_mono_16_khz_flac_without_its_silence(self):
        take = _wav(44100, 2, before=2.0, speech=0.7, after=3.0)

        prepared = TakeUpload().prepare(take, "audio/wav")

        rate, total, _samples = read_flac(prepared.data)
        assert prepared.mime == FLAC and rate == 16000
        assert total / rate == pytest.approx(0.6 + 0.7 + 0.5, abs=0.05)
        assert prepared.lead == pytest.approx(1.4, abs=0.02)
        assert prepared.seconds == pytest.approx(5.7, abs=0.01)
        assert len(prepared.data) < len(take) / 20

    def test_as_wav_for_a_server_that_reads_no_flac(self):
        take = _wav(44100, 1, before=1.0, speech=0.5, after=2.0)

        prepared = TakeUpload().prepare(take, "audio/wav", flac=False)

        with wave.open(io.BytesIO(prepared.data)) as handle:
            assert (handle.getnchannels(), handle.getframerate()) == (1, 16000)
        assert prepared.mime == WAV

    @pytest.mark.parametrize(
        "audio,mime", [(b"a", "audio/wav"), (b"ID3...", "audio/mpeg")]
    )
    def test_what_it_cannot_read_goes_as_it_came(self, audio, mime):
        prepared = TakeUpload().prepare(audio, mime)

        assert (prepared.data, prepared.mime, prepared.changed) == (audio, mime, False)
        assert prepared.restore({"duration": 1.0}) == {"duration": 1.0}

    def test_one_take_is_prepared_once(self):
        upload = TakeUpload()
        take = _wav(16000, 1, before=1.0, speech=0.5, after=2.0)

        assert upload.prepare(take) is upload.prepare(take)

    def test_the_reply_s_timings_are_put_back_in_the_take_s_time(self):
        take = _wav(16000, 1, before=2.0, speech=0.5, after=2.0)
        prepared = TakeUpload().prepare(take)

        restored = prepared.restore(
            {
                "text": "surf",
                "duration": 1.6,
                "words": [{"word": "surf", "start": 0.6, "end": 1.0}],
                "segments": [{"start": 0.0, "end": 1.6, "text": "surf"}],
                "phonemes": [{"phoneme": "s", "start": -1, "end": 0.7}],
            }
        )

        lead = prepared.lead
        assert restored["words"][0]["start"] == pytest.approx(0.6 + lead)
        assert restored["segments"][0]["end"] == pytest.approx(1.6 + lead)
        assert restored["phonemes"][0]["start"] == -1  # no time stays no time
        assert restored["duration"] == pytest.approx(4.5, abs=0.01)
        assert "KB flac" in prepared.summary()
