"""Small value types shared across every schema: ``Kind``, ``Mode``, ``Scope``; and ``Health``,
``GET /health``'s body."""

from __future__ import annotations

import dataclasses
import enum


class Kind(str, enum.Enum):
    """What a model may be for. Also the first path segment of a filter pattern (§2.5)."""

    TEXT = "text"
    STT = "stt"
    TTS = "tts"
    EMBEDDINGS = "embeddings"
    IMAGE = "image"


class Mode(str, enum.Enum):
    """Where a model runs."""

    CPU = "cpu"
    GPU = "gpu"


class Scope(str, enum.Enum):
    """What a token may do: use the server, or change it too."""

    USE = "use"
    ADMIN = "admin"


@dataclasses.dataclass(frozen=True)
class Health:
    """``GET /health`` (no token needed): the server answers, and which version it is — what a
    client reads to say plainly that a server is too old for it."""

    status: str
    version: str
