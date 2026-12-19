"""``POST /v1/audio/transcriptions``: a multipart form in, one of two JSON shapes out (or
plain text, for ``response_format=text``).

Holds ``TranscriptionForm``, ``TranscriptionWord``, ``TranscriptionSegment``,
``TranscriptionPhoneme``, ``ReferencePhonemes``, ``Transcription``, ``VerboseTranscription``;
and two Omnia extensions that serve a transcription (1.3): ``TranscriptScore`` and
``TranscriptScores`` (``POST /v1/audio/score``), ``SoundAlikes`` (``GET /v1/audio/neighbours``).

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
