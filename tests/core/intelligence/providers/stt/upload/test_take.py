"""``TakeUpload``: a take sent as mono 16 kHz FLAC without its silence, the reply's timings put
back in the take's own time; anything it cannot read goes as it came."""

from __future__ import annotations

import io
import math
import wave
from array import array

import pytest

from omnia.core.intelligence.providers.stt.upload.take import (
    FLAC,
    WAV,
    FlacSupport,
    TakeUpload,
)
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

    def test_the_wait_before_speech_goes_when_the_listen_says_where_it_began(self):
        rate = 16000
        quiet, word = [20, -20], [6000, -6000]
        samples = [9000] * 160 + quiet * (rate * 2) + word * (rate // 4) + quiet * rate
        out = io.BytesIO()
        with wave.open(out, "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(rate)
            handle.writeframes(array("h", samples).tobytes())
        take = out.getvalue()

        whole, told = TakeUpload(), TakeUpload()
        told.speech_began(take, 4.0)

        # The click at the start alone keeps the wait after it.
        assert whole.prepare(take).lead == 0.0
        assert told.prepare(take).lead == pytest.approx(3.4, abs=0.01)
        assert told.prepare(take).seconds == whole.prepare(take).seconds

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

    def test_a_take_of_its_wav_header_alone_is_empty_and_never_encoded(self):
        header = _wav(16000, 1, before=0.0, speech=0.0, after=0.0)

        prepared = TakeUpload().prepare(header)

        assert TakeUpload.empty(header) and TakeUpload.empty(b"", "audio/webm")
        assert (prepared.data, prepared.changed) == (b"", False)

    @pytest.mark.parametrize(
        "audio,mime", [(b"a", "audio/wav"), (b"ID3...", "audio/mpeg")]
    )
    def test_a_take_it_cannot_read_is_not_empty(self, audio, mime):
        assert not TakeUpload.empty(audio, mime)

    def test_every_thread_shares_one_instance(self):
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(8) as pool:
            found = set(pool.map(lambda _: id(TakeUpload.shared()), range(32)))

        assert found == {id(TakeUpload.shared())}


class _RefusedError(Exception):
    def __init__(self, of_audio: bool) -> None:
        super().__init__("refused")
        self.of_audio = of_audio


class TestSend:
    """FLAC first, WAV again only for a refusal of the FLAC itself, remembered per server."""

    _SERVER = ("https://h/v1", "whisper-1")

    def _send(self, upload, refuse):
        sent = []

        def post(take):
            sent.append(take.mime)
            refusal = refuse(take.mime)
            if refusal is not None:
                raise refusal
            return "heard"

        take = _wav(16000, 1, before=0.5, speech=0.5, after=0.5)
        found = upload.send(
            take,
            WAV,
            post,
            server=self._SERVER,
            error=_RefusedError,
            refuses_flac=lambda exc: exc.of_audio,
        )
        return found, sent

    def test_a_refusal_of_the_flac_is_sent_as_wav_and_remembered(self):
        upload = TakeUpload()

        (take, reply), sent = self._send(
            upload, lambda mime: _RefusedError(True) if mime == FLAC else None
        )

        assert (take.mime, reply, sent) == (WAV, "heard", [FLAC, WAV])
        assert not FlacSupport.reads(*self._SERVER)
        assert self._send(upload, lambda mime: None)[1] == [WAV]

    def test_any_other_refusal_is_raised_and_never_sent_as_wav(self):
        sent = []

        def refuse(mime):
            sent.append(mime)
            return _RefusedError(False)

        with pytest.raises(_RefusedError):
            self._send(TakeUpload(), refuse)

        assert sent == [FLAC] and FlacSupport.reads(*self._SERVER)


class TestAboutAudio:
    @pytest.mark.parametrize(
        ("status", "said"),
        [
            (415, ""),
            (400, "Invalid file format. Supported formats: wav"),
            (422, "could not decode audio"),
            (400, "file must be one of the following types: [flac mp3 wav]"),
        ],
    )
    def test_a_refusal_of_the_audio(self, status, said):
        assert FlacSupport.about_audio(status, said)

    @pytest.mark.parametrize(
        ("status", "said"),
        [
            (400, "timestamp_granularities is not supported for this model"),
            (400, "response_format verbose_json is not supported"),
            (422, '{"detail":[{"loc":["body","timestamp_granularities[]"]}]}'),
            (500, "could not decode audio"),
        ],
    )
    def test_a_refusal_of_something_else(self, status, said):
        assert not FlacSupport.about_audio(status, said)
