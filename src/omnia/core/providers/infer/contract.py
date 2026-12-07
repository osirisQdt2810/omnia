"""omnia-infer's API contract, as Omnia imports it: the ONE place that names the client package.

Every class Omnia uses from the vendored client — the two clients, the error model, the
transport protocol and the typed schemas — is imported here and from nowhere else; every other
module imports it from this one (inside a function or under ``TYPE_CHECKING``, so Omnia still
starts when the vendored copy is broken, §5.2). When the client moves (omnia-infer 0.7 serves
it as ``omnia_infer.client``, its clients in ``inference``/``admin``), these imports are the
whole switch.
"""

from __future__ import annotations

from omnia_infer_client import AdminClient, InferClient
from omnia_infer_client.codec import Codec
from omnia_infer_client.errors import ErrorCode, InferError
from omnia_infer_client.schemas.admin.jobs import Job
from omnia_infer_client.schemas.admin.library import (
    LibraryListing,
    LibraryModel,
    ModelModeState,
)
from omnia_infer_client.schemas.admin.machine import MachineReport
from omnia_infer_client.schemas.admin.selection import (
    ModelChoice,
    Selection,
    SelectionUpdate,
)
from omnia_infer_client.schemas.admin.settings import IdlePolicy, ServerSettings
from omnia_infer_client.schemas.admin.status import StopRequest
from omnia_infer_client.schemas.openai.embeddings import EmbeddingRequest
from omnia_infer_client.schemas.openai.speech import SpeechRequest
from omnia_infer_client.transport import StreamResponse, Transport, TransportResponse

__all__ = [
    "AdminClient",
    "Codec",
    "EmbeddingRequest",
    "ErrorCode",
    "IdlePolicy",
    "InferClient",
    "InferError",
    "Job",
    "LibraryListing",
    "LibraryModel",
    "MachineReport",
    "ModelChoice",
    "ModelModeState",
    "Selection",
    "SelectionUpdate",
    "ServerSettings",
    "SpeechRequest",
    "StopRequest",
    "StreamResponse",
    "Transport",
    "TransportResponse",
]
