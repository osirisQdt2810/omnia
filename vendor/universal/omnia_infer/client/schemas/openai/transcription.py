"""``POST /v1/audio/transcriptions``: a multipart form in, one of two JSON shapes out (or
plain text, for ``response_format=text``).

Holds ``TranscriptionForm``, ``TranscriptionWord``, ``TranscriptionSegment``,
``TranscriptionPhoneme``, ``ReferencePhonemes``, ``Transcription``, ``VerboseTranscription``;
and two Omnia extensions that serve a transcription (1.3): ``TranscriptScore`` and
``TranscriptScores`` (``POST /v1/audio/score``), ``SoundAlikes`` (``GET /v1/audio/neighbours``);
and a live transcription's messages (1.5, D50): ``StreamStart`` and ``StreamEvent`` (with
``StreamEventType``), ``WebSocket /v1/audio/stream``; and a voice-activity stream's (1.7, D52):
``ActivityStart`` and ``ActivityEvent`` (with ``ActivityEventType``), ``WebSocket
/v1/audio/activity``.

``POST /v1/audio/score`` (capability ``score``: a Whisper model, or a phoneme model, 1.4) takes
the same form's ``file``, ``model`` and ``language`` with one ``candidates`` field per candidate
transcript, and answers each candidate's mean natural-log probability per token given the clip
(teacher-forced, length-normalised): ``exp(a.logprob - b.logprob)`` is how likely ``a`` is next
to ``b``. A phoneme model (1.4, D49) scores each candidate by its phonemes instead (the server's
G2P, force-aligned under the CTC model, no language model; the mean per phoneme), lists them in
each score's ``phonemes`` and says what it heard in ``heard``.
``GET /v1/audio/neighbours?word=&limit=&language=`` names the English words that sound like a
word (from CMUdict and wordfreq, CC BY-SA 4.0), most alike and most common first, for a
``prompt``.

A phoneme model (capability ``phonemes``, 1.2, D46) answers its heard IPA as ``text`` (one space
between phonemes), names its alphabet in ``phoneme_inventory`` and, for a ``reference_text``,
gives that text's phonemes word by word in ``reference_phonemes`` (``reference_inventory`` when
their alphabet differs); ``verbose_json`` adds each phoneme with its time in ``phonemes``.

``WebSocket /v1/audio/stream`` (capability ``stream``, 1.5, D50) transcribes while the speaker
talks: the client opens the socket (the token in ``Authorization``, a mode in ``X-Omnia-Mode``),
sends one text frame, a :class:`StreamStart`, then binary frames of 16-bit little-endian mono
PCM at its ``sample_rate``, and at the end a ``{"type": "finish"}`` text frame (or ``cancel``).
The server answers text frames, each a :class:`StreamEvent`: ``ready`` once the model listens,
``partial`` (the whole text heard so far, tentative) as the audio arrives, ``endpoint`` once
after the speaker stops (a pause of ``endpoint_ms`` after words), and after ``finish`` one
``final`` (the whole utterance decoded again, with the model's full context or the start's
``final_model``), then it closes. A refusal is one ``error`` event (its ``error`` the body every
route answers with), then the close; a language the model cannot stream is
``language_unsupported``.

``WebSocket /v1/audio/activity`` (a model of kind ``vad``, 1.7, D52) says where a live recording
is speech: the same socket, its first frame an :class:`ActivityStart`, its audio the same. The
server answers one ``ready``, then an ``activity`` for the audio it has judged: the next windows'
speech probabilities, in order and without a gap. ``{"type": "cancel"}``, or closing the socket,
ends it.
"""

from __future__ import annotations

import dataclasses
from typing import Optional


@dataclasses.dataclass(frozen=True)
class TranscriptionForm:
    """The multipart fields a request may carry; ``file`` itself is handled separately
    (``forms.MultipartForm``), never loaded whole as a dataclass field."""

    model: str = ""
    language: str = ""
    prompt: str = ""
    response_format: str = "json"
    temperature: float = 0.0
    word_timestamps: bool = False
    #: The text the audio is meant to be (1.2): a phoneme model gives its phonemes back as
    #: ``reference_phonemes``; every other model ignores it, and no model hears with it. At most
    #: 1000 characters.
    reference_text: str = ""


@dataclasses.dataclass(frozen=True)
class TranscriptionWord:
    word: str
    start: float
    end: float
    probability: float = 1.0


@dataclasses.dataclass(frozen=True)
class TranscriptionSegment:
    id: int
    start: float
    end: float
    text: str
    #: None from a backend that reports no probability (1.2); 0.0 when the reply omits the key
    #: (a server before 1.2).
    avg_logprob: Optional[float] = 0.0
    no_speech_prob: float = 0.0
    confidence: Optional[float] = None


@dataclasses.dataclass(frozen=True)
class TranscriptionPhoneme:
    """One phoneme a phoneme model heard (``verbose_json``)."""

    phoneme: str
    start: float
    end: float
    probability: float = 1.0


@dataclasses.dataclass(frozen=True)
class ReferencePhonemes:
    """One word of ``reference_text`` and the phonemes it should sound like; none for a word the
    server's G2P does not know."""

    word: str
    phonemes: tuple[str, ...] = ()


@dataclasses.dataclass(frozen=True)
class Transcription:
    text: str
    language: str = ""
    confidence: Optional[float] = None
    model: str = ""
    duration: Optional[float] = None
    #: A phoneme model's alphabet (``espeak-ipa``, ``gruut-ipa``); "" for a word model.
    phoneme_inventory: str = ""
    reference_phonemes: tuple[ReferencePhonemes, ...] = ()
    #: The reference's alphabet, when it is not ``phoneme_inventory``.
    reference_inventory: str = ""


@dataclasses.dataclass(frozen=True)
class VerboseTranscription:
    text: str
    language: str = ""
    confidence: Optional[float] = None
    model: str = ""
    duration: Optional[float] = None
    task: str = "transcribe"
    segments: tuple[TranscriptionSegment, ...] = ()
    words: tuple[TranscriptionWord, ...] = ()
    phoneme_inventory: str = ""
    reference_phonemes: tuple[ReferencePhonemes, ...] = ()
    reference_inventory: str = ""
    phonemes: tuple[TranscriptionPhoneme, ...] = ()


@dataclasses.dataclass(frozen=True)
class TranscriptScore:
    """One candidate transcript's score (1.3): its tokens' mean natural-log probability given
    the clip, over ``tokens`` tokens (the model's own; Whisper reads a leading space). From a
    phoneme model (1.4) the tokens are the candidate's phonemes, listed in ``phonemes`` in
    the model's alphabet; ``tokens`` 0 and no phonemes: a candidate its G2P could not read
    (a word it does not know), scored at the floor."""

    text: str
    logprob: float
    tokens: int = 0
    phonemes: tuple[str, ...] = ()


@dataclasses.dataclass(frozen=True)
class TranscriptScores:
    """``POST /v1/audio/score``'s reply (1.3): every candidate's score, in the order sent."""

    scores: tuple[TranscriptScore, ...] = ()
    model: str = ""
    #: The language the candidates were scored in: the request's, or the one detected.
    language: str = ""
    duration: Optional[float] = None
    #: A phoneme model's (1.4): what it heard, its phonemes with a space between them.
    heard: str = ""
    #: A phoneme model's alphabet (``espeak-ipa``); "" from a Whisper model.
    phoneme_inventory: str = ""


@dataclasses.dataclass(frozen=True)
class SoundAlikes:
    """``GET /v1/audio/neighbours``' reply (1.3): words that sound like ``word``, lowercase,
    most alike and most common first; none for a word the table does not hold."""

    word: str
    neighbours: tuple[str, ...] = ()
    language: str = "en"


class StreamEventType:
    """What a :class:`StreamEvent` says (its ``type``)."""

    READY = "ready"
    PARTIAL = "partial"
    ENDPOINT = "endpoint"
    FINAL = "final"
    ERROR = "error"


@dataclasses.dataclass(frozen=True)
class StreamStart:
    """A live transcription's first text frame (1.5): what to listen with, and to what."""

    #: A model with the ``stream`` capability ("": the kind's first installed one).
    model: str = ""
    #: The spoken language ("": the model's own default); one it cannot stream is refused.
    language: str = ""
    #: The binary frames' rate, in Hz (16-bit mono PCM); resampled to the model's own.
    sample_rate: int = 16000
    #: The model that decodes the whole utterance after ``finish`` ("": the streaming model
    #: itself, with its full context).
    final_model: str = ""
    #: The pause after words, in milliseconds, that sends ``endpoint`` (0: the server's, 1200).
    endpoint_ms: int = 0
    type: str = "start"


@dataclasses.dataclass(frozen=True)
class StreamEvent:
    """One server text frame of a live transcription (1.5)."""

    #: A :class:`StreamEventType` value.
    type: str
    #: ``partial``: everything heard so far (tentative); ``final``: the whole utterance.
    text: str = ""
    model: str = ""
    #: ``final``: the language decoded in ("" when the model names none).
    language: str = ""
    #: Seconds of audio received when it was sent.
    audio_seconds: float = 0.0
    #: ``ready``: the languages the model streams.
    languages: tuple[str, ...] = ()
    #: ``final``: the model that decoded it (the streaming model's own id for a full-context
    #: pass).
    final_model: str = ""
    #: ``error``: the error body's ``error`` object (``message``, ``code``, ...).
    error: Optional[dict] = None


class ActivityEventType:
    """What an :class:`ActivityEvent` says (its ``type``)."""

    READY = "ready"
    ACTIVITY = "activity"
    ERROR = "error"


@dataclasses.dataclass(frozen=True)
class ActivityStart:
    """A voice-activity stream's first text frame: what listens, and to what."""

    #: A model of kind ``vad`` ("": the first installed one).
    model: str = ""
    #: The binary frames' rate, in Hz; resampled to the model's own.
    sample_rate: int = 16000
    type: str = "start"


@dataclasses.dataclass(frozen=True)
class ActivityEvent:
    """One server text frame of a voice-activity stream."""

    #: An :class:`ActivityEventType` value.
    type: str
    model: str = ""
    #: ``ready``: the audio one probability covers, in milliseconds. Window ``n`` is the audio
    #: from ``n * window_ms`` after the first sample sent.
    window_ms: float = 0.0
    #: ``activity``: the first window's number, counted from 0 at the first sample sent.
    first: int = 0
    #: ``activity``: how likely each window is speech (0 to 1).
    probabilities: tuple[float, ...] = ()
    #: ``error``: the error body's ``error`` object (``message``, ``code``, ...).
    error: Optional[dict] = None
