"""omnia-infer's API contract, as Omnia imports it: the ONE place that names the client package.

Every class Omnia uses from the vendored client — the two clients, the error model, the
transport protocol and the typed schemas — is imported here and from nowhere else; every other
module imports it from this one (inside a function or under ``TYPE_CHECKING``, so Omnia still
starts when the vendored copy is broken, §5.2). A move of the client is one edit here.

Since omnia-infer 0.7 the client is ``omnia_infer.client``, and ``vendor/universal/omnia_infer``
holds ONLY ``omnia_infer/__init__.py`` and ``client/`` (``scripts/packaging/contract_vendor.py``).
That copy can never be taken for a server install: it carries no ``*.dist-info`` and no server
or ``cli`` module; Omnia reads "installed" from the runtime venv's own marker, never from an
import; and the runtime's processes run their venv's interpreter with ``PYTHONPATH`` stripped,
so the real server never sees this copy (nor this copy the server).
"""

from __future__ import annotations

from omnia_infer.client import AdminClient, ErrorCode, InferClient, InferError
from omnia_infer.client.api_paths import ApiPaths
from omnia_infer.client.codec import Codec
from omnia_infer.client.schemas.admin.jobs import Job
from omnia_infer.client.schemas.admin.library import (
    LibraryListing,
    LibraryModel,
    ModelModeState,
)
from omnia_infer.client.schemas.admin.machine import MachineReport
from omnia_infer.client.schemas.admin.settings import IdlePolicy, ServerSettings
from omnia_infer.client.schemas.admin.status import StopRequest
from omnia_infer.client.schemas.openai.embeddings import EmbeddingRequest
from omnia_infer.client.schemas.openai.images import OcrPage
from omnia_infer.client.schemas.openai.speech import SpeechRequest
from omnia_infer.client.schemas.openai.transcription import (
    ActivityEvent,
    ActivityEventType,
    ActivityStart,
    StreamEvent,
    StreamEventType,
    StreamStart,
)
from omnia_infer.client.schemas.values import MODE_HEADER, Health
from omnia_infer.client.streaming import (
    ActivityStream,
    TranscriptStream,
    WebSocket,
)
from omnia_infer.client.transport import StreamResponse, Transport, TransportResponse

__all__ = [
    "MODE_HEADER",
    "ActivityEvent",
    "ActivityEventType",
    "ActivityStart",
    "ActivityStream",
    "AdminClient",
    "ApiPaths",
    "Codec",
    "EmbeddingRequest",
    "ErrorCode",
    "Health",
    "IdlePolicy",
    "InferClient",
    "InferError",
    "Job",
    "LibraryListing",
    "LibraryModel",
    "MachineReport",
    "ModelModeState",
    "OcrPage",
    "ServerSettings",
    "SpeechRequest",
    "StopRequest",
    "StreamEvent",
    "StreamEventType",
    "StreamResponse",
    "StreamStart",
    "TranscriptStream",
    "Transport",
    "TransportResponse",
    "WebSocket",
]
