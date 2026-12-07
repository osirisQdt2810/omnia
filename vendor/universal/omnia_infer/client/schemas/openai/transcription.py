"""``POST /v1/audio/transcriptions``: a multipart form in, one of two JSON shapes out (or
plain text, for ``response_format=text``).

Holds ``TranscriptionForm``, ``TranscriptionWord``, ``TranscriptionSegment``, ``Transcription``,
``VerboseTranscription``.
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
    avg_logprob: float = 0.0
    no_speech_prob: float = 0.0
    confidence: Optional[float] = None


@dataclasses.dataclass(frozen=True)
class Transcription:
    text: str
    language: str = ""
    confidence: Optional[float] = None
    model: str = ""
    duration: Optional[float] = None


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
