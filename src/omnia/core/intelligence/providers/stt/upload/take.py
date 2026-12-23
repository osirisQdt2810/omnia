"""A recorded take made as small as it can be before it is uploaded (:class:`TakeUpload`, pure).

Every take is sent whole to the speech model, and on a slow or lossy link the upload, not the
model, is what the learner waits for: a seven-second 44.1 kHz WAV is 620 KB, which a link that
carries 25 KB/s takes 25 seconds to send while the model needs 0.3 s. :class:`TakeUpload`
sends the same speech in a fraction of that:

* mono, at 16 kHz (what every speech model hears; its server would resample it anyway);
* the silence before the first word and after the last cut off, with a margin
  (:class:`~.edges.SpeechEdges`);
* as FLAC, lossless (:class:`~.flac.FlacEncoder`), or as WAV for a server that refused FLAC.

A take it cannot read (not a 16-bit PCM WAV) goes as it came. What a server answers is in the
uploaded clip's time; :meth:`PreparedTake.restore` puts its timings back in the take's own, so a
word's start and the take's duration read as if the whole take had been sent.

Pure: stdlib only, no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import hashlib
import io
import sys
import threading
import wave
from array import array
from collections import OrderedDict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.providers.stt.upload.edges import SpeechEdges
from omnia.core.intelligence.providers.stt.upload.flac import FlacEncoder
from omnia.core.intelligence.providers.stt.upload.resampler import Resampler

#: The rate a take is uploaded at: what Whisper, Parakeet and the phoneme models hear.
TARGET_RATE = 16000
WAV = "audio/wav"
FLAC = "audio/flac"
#: The MIME types read as a WAV take.
_WAV_TYPES = frozenset({"audio/wav", "audio/x-wav", "audio/wave"})
#: The reply lists whose rows carry ``start``/``end`` times in seconds.
_TIMED_LISTS = ("words", "segments", "phonemes")
#: How many prepared takes are kept: one take is sent several times (a prompted transcript
#: heard again plainly, then scored), and each is prepared once.
_KEPT = 4


@dataclass(frozen=True)
class PreparedTake:
    """A take as it is uploaded.

    Attributes:
        data: The bytes sent.
        mime: Their type (:data:`FLAC`, :data:`WAV`, or the take's own when it went as it came).
        lead: Seconds cut from the start of the take (0: none).
        seconds: The whole take's duration (None: not known, the take went as it came).
        recorded: The size of the take as recorded, in bytes.
    """

    data: bytes
    mime: str
    lead: float = 0.0
    seconds: Optional[float] = None
    recorded: int = 0

    @property
    def changed(self) -> bool:
        """Whether anything was made smaller (False: the take goes as it came)."""
        return self.seconds is not None

    def restore(self, reply: Mapping[str, Any]) -> dict[str, Any]:
        """``reply`` with its timings in the take's own time: each timed row of ``words``,
        ``segments`` and ``phonemes`` moved by :attr:`lead`, and ``duration`` the take's.
        """
        restored = dict(reply)
        if not self.changed:
            return restored
        if self.lead:
            for key in _TIMED_LISTS:
                rows = restored.get(key)
                if isinstance(rows, list):
                    restored[key] = [self._shifted(row) for row in rows]
        if isinstance(restored.get("duration"), (int, float)) and not isinstance(
            restored.get("duration"), bool
        ):
            restored["duration"] = round(float(self.seconds or 0.0), 2)
        return restored

    def summary(self) -> str:
        """One line for the log: what was sent against what was recorded (never the audio)."""
        if not self.changed:
            return f"{len(self.data) // 1024} KB as recorded ({self.mime})"
        return (
            f"{len(self.data) // 1024} KB {self.mime.split('/')[-1]} "
            f"(recorded {self.recorded // 1024} KB, {self.seconds:.1f} s, "
            f"{self.lead:.1f} s cut before the speech)"
        )

    def _shifted(self, row: Any) -> Any:
        if not isinstance(row, dict):
            return row
        moved = dict(row)
        for key in ("start", "end"):
            value = moved.get(key)
            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and value >= 0
            ):
                moved[key] = round(float(value) + self.lead, 3)
        return moved


class TakeUpload:
    """Makes takes small for upload (see the module docstring); one instance serves every
    provider, and keeps the last few takes it prepared."""

    #: The one every provider shares, so a take sent to the speech model and then to the
    #: Scoring model is prepared once.
    _shared: ClassVar[Optional[TakeUpload]] = None

    def __init__(self) -> None:
        self._kept: OrderedDict[tuple[bytes, bool], PreparedTake] = OrderedDict()
        self._lock = threading.Lock()

    @classmethod
    def shared(cls) -> TakeUpload:
        """The instance every provider uses."""
        if cls._shared is None:
            cls._shared = cls()
        return cls._shared

    def prepare(
        self, audio: bytes, mime: str = WAV, *, flac: bool = True
    ) -> PreparedTake:
        """``audio`` (of type ``mime``) as it should be uploaded: FLAC when ``flac``, else WAV,
        or as it came when it is not a 16-bit PCM WAV take."""
        if mime.strip().lower() not in _WAV_TYPES:
            return PreparedTake(audio, mime, recorded=len(audio))
        key = (hashlib.sha1(audio).digest(), flac)
        with self._lock:
            if key in self._kept:
                self._kept.move_to_end(key)
                return self._kept[key]
        prepared = self._prepared(audio, mime, flac)
        with self._lock:
            self._kept[key] = prepared
            while len(self._kept) > _KEPT:
                self._kept.popitem(last=False)
        return prepared

    @staticmethod
    def _prepared(audio: bytes, mime: str, flac: bool) -> PreparedTake:
        read = _read_wav(audio)
        if read is None:
            return PreparedTake(audio, mime, recorded=len(audio))
        samples, rate = read
        seconds = len(samples) / rate if rate else 0.0
        span = SpeechEdges(rate).span(samples)
        kept: Sequence[int] = samples[span.start : span.end]
        if rate > TARGET_RATE:
            kept = Resampler(rate, TARGET_RATE).resample(kept)
            out_rate = TARGET_RATE
        else:
            out_rate = rate
        data, out_mime = (
            (FlacEncoder(out_rate).encode(kept), FLAC)
            if flac
            else (_wav_bytes(kept, out_rate), WAV)
        )
        if len(data) >= len(audio):
            return PreparedTake(audio, mime, recorded=len(audio))
        return PreparedTake(
            data, out_mime, span.start / rate, round(seconds, 3), len(audio)
        )


def _read_wav(audio: bytes) -> Optional[tuple[array[int], int]]:
    """``(mono samples, rate)`` of a 16-bit PCM WAV take, or None for anything else."""
    try:
        with wave.open(io.BytesIO(audio), "rb") as handle:
            if handle.getsampwidth() != 2 or handle.getcomptype() != "NONE":
                return None
            channels, rate = handle.getnchannels(), handle.getframerate()
            frames = handle.readframes(handle.getnframes())
    except (wave.Error, EOFError, ValueError):
        return None
    if channels < 1 or rate <= 0:
        return None
    samples = array("h")
    samples.frombytes(frames[: len(frames) - len(frames) % 2])
    if sys.byteorder == "big":
        samples.byteswap()
    if channels == 1:
        return samples, rate
    lanes = [samples[channel::channels] for channel in range(channels)]
    return (
        array("h", (sum(frame) // channels for frame in zip(*lanes, strict=False))),
        rate,
    )


def _wav_bytes(samples: Any, rate: int) -> bytes:
    """``samples`` (16-bit mono) as a WAV file."""
    pcm = array("h", samples)
    if sys.byteorder == "big":
        pcm.byteswap()
    out = io.BytesIO()
    with wave.open(out, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(pcm.tobytes())
    return out.getvalue()
