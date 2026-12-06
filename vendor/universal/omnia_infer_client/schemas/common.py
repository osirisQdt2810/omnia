"""Small value types shared across every schema: ``Kind``, ``Mode``, ``Scope``."""

from __future__ import annotations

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
