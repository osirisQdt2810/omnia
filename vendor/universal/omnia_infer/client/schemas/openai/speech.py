"""``POST /v1/audio/speech`` and ``GET /v1/audio/voices`` (an Omnia extension; OpenAI has no
voice listing endpoint, but every TTS engine can describe its own voices).

Holds ``SpeechRequest``, ``VoiceInfo``, ``VoiceList``.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class SpeechRequest:
    model: str
    input: str
    voice: str = ""
    response_format: str = "mp3"
    speed: float = 1.0


@dataclasses.dataclass(frozen=True)
class VoiceInfo:
    id: str
    language: str = ""
    gender: str = ""
    name: str = ""


@dataclasses.dataclass(frozen=True)
class VoiceList:
    model: str
    voices: tuple[VoiceInfo, ...] = ()
