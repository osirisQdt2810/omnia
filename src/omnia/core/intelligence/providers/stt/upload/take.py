"""A recorded take made as small as it can be before it is uploaded (:class:`TakeUpload`, pure).

Every take is sent whole to the speech model, and on a slow or lossy link the upload, not the
model, is what the learner waits for: a seven-second 44.1 kHz WAV is 620 KB, which a link that
carries 25 KB/s takes 25 seconds to send while the model needs 0.3 s. :class:`TakeUpload`
sends the same speech in a fraction of that:

* mono, at 16 kHz (what every speech model hears; its server would resample it anyway);
* the silence before the first word and after the last cut off, with a margin
  (:class:`~.edges.SpeechEdges`), from where the listen heard speech begin when it says so
  (:meth:`TakeUpload.speech_began`);
* as FLAC, lossless (:class:`~.flac.FlacEncoder`), or as WAV for a server that refused FLAC
  (:class:`FlacSupport`, remembered per server and model; :meth:`TakeUpload.send` sends it again
  as WAV only when the refusal is of the audio itself).

A take it cannot read (not a 16-bit PCM WAV) goes as it came; one of no frames holds nothing to
send (:meth:`TakeUpload.empty`) and is never encoded. What a server answers is in the uploaded
clip's time; :meth:`PreparedTake.restore` puts its timings back in the take's own, so a word's
start and the take's duration read as if the whole take had been sent.

Pure: stdlib only, no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import hashlib
import io
import re
import sys
import threading
import wave
from array import array
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, ClassVar, Optional, TypeVar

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
#: What a server refuses an upload it cannot read with (a FastAPI one: 422).
REFUSALS = frozenset({400, 415, 422})
#: Words a refusal of the audio says ("Invalid file format", "could not decode audio",
#: "Unsupported Media Type"), and a refusal of a form field (``timestamp_granularities``,
#: ``response_format``) does not.
_ABOUT_AUDIO = re.compile(
    r"\b(?:audio|flac|wav|decod\w*|codec|media|file)\b", re.IGNORECASE
)
#: What a post of a prepared take returns, and the error it fails with.
_Reply = TypeVar("_Reply")
_Error = TypeVar("_Error", bound=Exception)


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


class FlacSupport:
    """Whether a server reads a take uploaded as FLAC, per base URL and model, for the session.

    Every server is sent FLAC first (omnia-infer, OpenAI and Groq read it); one that refuses
    it while the same take as WAV goes through is remembered, and sent WAV from then on
    (:meth:`TakeUpload.send`). The speech model's and the Scoring model's uploads share it.
    """

    _refused: ClassVar[set[tuple[str, str]]] = set()
    _lock: ClassVar[threading.Lock] = threading.Lock()

    @classmethod
    def reads(cls, base_url: str, model: str) -> bool:
        with cls._lock:
            return (base_url, model) not in cls._refused

    @classmethod
    def refuse(cls, base_url: str, model: str) -> None:
        with cls._lock:
            cls._refused.add((base_url, model))

    @classmethod
    def forget(cls) -> None:
        """Drop every refusal (a test, or a server that changed)."""
        with cls._lock:
            cls._refused.clear()

    @staticmethod
    def about_audio(status: Optional[int], said: str) -> bool:
        """Whether a refusal (HTTP ``status``, the server's words ``said``) is of the audio
        itself, so the same take as WAV may go through: 415 (Unsupported Media Type), or a
        400 or 422 whose words name the audio, its file or its codec. A refusal of a form
        field (``timestamp_granularities``) is not: WAV would be refused too, after the
        largest upload of all."""
        if status == 415:
            return True
        return status in REFUSALS and bool(_ABOUT_AUDIO.search(said))


class TakeUpload:
    """Makes takes small for upload (see the module docstring); one instance serves every
    provider, and keeps the last few takes it prepared."""

    #: The one every provider shares, so a take sent to the speech model and then to the
    #: Scoring model is prepared once.
    _shared: ClassVar[Optional[TakeUpload]] = None
    _shared_lock: ClassVar[threading.Lock] = threading.Lock()

    def __init__(self) -> None:
        self._kept: OrderedDict[tuple[bytes, bool], PreparedTake] = OrderedDict()
        #: When speech began in a take, by its digest (:meth:`speech_began`).
        self._began: OrderedDict[bytes, float] = OrderedDict()
        self._lock = threading.Lock()

    @classmethod
    def shared(cls) -> TakeUpload:
        """The instance every provider uses (two threads asking at once get the same one)."""
        with cls._shared_lock:
            if cls._shared is None:
                cls._shared = cls()
            return cls._shared

    def speech_began(self, audio: bytes, seconds: float) -> None:
        """Speech begins ``seconds`` into the take ``audio``, as whoever listened to it heard:
        the wait before is not uploaded, whatever sounded in it. Said before it is sent.
        """
        with self._lock:
            self._began[hashlib.sha1(audio).digest()] = seconds
            while len(self._began) > _KEPT:
                self._began.popitem(last=False)

    @staticmethod
    def empty(audio: bytes, mime: str = WAV) -> bool:
        """Whether ``audio`` holds nothing to send: no bytes, or a WAV take of its header
        alone (no frames). A take it cannot read is not empty: it goes as it came."""
        if not audio:
            return True
        if mime.strip().lower() not in _WAV_TYPES:
            return False
        try:
            with wave.open(io.BytesIO(audio), "rb") as handle:
                return handle.getnframes() == 0
        except (wave.Error, EOFError, ValueError):
            return False

    def send(
        self,
        audio: bytes,
        mime: str,
        post: Callable[[PreparedTake], _Reply],
        *,
        server: tuple[str, str],
        error: type[_Error],
        refuses_flac: Callable[[_Error], bool],
    ) -> tuple[PreparedTake, _Reply]:
        """``post`` of ``audio`` made small (:meth:`prepare`): as FLAC, or as WAV to a
        ``server`` (its base URL and model) that refused FLAC this session (:class:`FlacSupport`).

        When ``post`` fails a FLAC upload with an ``error`` that ``refuses_flac`` says is a
        refusal of the FLAC itself, the same take is posted again as WAV, and once that goes
        through the server is sent WAV from then on. Any other failure, and the WAV's own, is
        raised as it came.

        Returns:
            The take as it was posted, and what ``post`` returned for it.
        """
        upload = self.prepare(audio, mime, flac=FlacSupport.reads(*server))
        try:
            return upload, post(upload)
        except error as exc:
            if upload.mime != FLAC or not refuses_flac(exc):
                raise
        wav = self.prepare(audio, mime, flac=False)
        reply = post(wav)
        FlacSupport.refuse(*server)
        return wav, reply

    def prepare(
        self, audio: bytes, mime: str = WAV, *, flac: bool = True
    ) -> PreparedTake:
        """``audio`` (of type ``mime``) as it should be uploaded: FLAC when ``flac``, else WAV,
        or as it came when it is not a 16-bit PCM WAV take."""
        if mime.strip().lower() not in _WAV_TYPES:
            return PreparedTake(audio, mime, recorded=len(audio))
        key = (hashlib.sha1(audio).digest(), flac)
        with self._lock:
            begins = self._began.get(key[0])
            if key in self._kept:
                self._kept.move_to_end(key)
                return self._kept[key]
        prepared = self._prepared(audio, mime, flac, begins)
        with self._lock:
            self._kept[key] = prepared
            while len(self._kept) > _KEPT:
                self._kept.popitem(last=False)
        return prepared

    @staticmethod
    def _prepared(
        audio: bytes, mime: str, flac: bool, begins: Optional[float]
    ) -> PreparedTake:
        read = _read_wav(audio)
        if read is None:
            return PreparedTake(audio, mime, recorded=len(audio))
        samples, rate = read
        if not samples:
            # Its header alone (:meth:`empty`): nothing to send, so nothing is encoded.
            return PreparedTake(b"", mime, recorded=len(audio))
        seconds = len(samples) / rate if rate else 0.0
        span = SpeechEdges(rate).span(samples, begins)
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
