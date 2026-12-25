"""Small value types shared across every schema: ``Kind``, ``Mode``, ``Scope``, ``ModelRef``;
``Health``, ``GET /health``'s body; and ``MODE_HEADER``, the request header that names a mode."""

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
    #: Text read off a page image (1.6, D51).
    OCR = "ocr"
    #: Whether a sound is speech, followed live (1.7, D52).
    VAD = "vad"


class Mode(str, enum.Enum):
    """Where a model runs."""

    CPU = "cpu"
    GPU = "gpu"


#: The request header a ``/v1`` call names its mode in (``cpu`` or ``gpu``); the body's ``model``
#: stays the bare id. Without it, the server takes the mode the model is loaded in now, else GPU
#: where the model is installed for it and the GPU can run it, else CPU.
MODE_HEADER = "X-Omnia-Mode"


@dataclasses.dataclass(frozen=True)
class ModelRef:
    """One model in one mode: what the server loads, keeps and unloads. In-process only: it is
    never written into a request's ``model`` (the mode travels in :data:`MODE_HEADER`)."""

    id: str
    mode: Mode

    def __str__(self) -> str:
        return f"{self.id} ({self.mode.value})"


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
