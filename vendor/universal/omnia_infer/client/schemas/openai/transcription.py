"""``POST /v1/audio/transcriptions``: a multipart form in, one of two JSON shapes out (or
plain text, for ``response_format=text``).

Holds ``TranscriptionForm``, ``TranscriptionWord``, ``TranscriptionSegment``,
``TranscriptionPhoneme``, ``ReferencePhonemes``, ``Transcription``, ``VerboseTranscription``.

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
    #: None from a backend that reports no probability (1.2).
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
