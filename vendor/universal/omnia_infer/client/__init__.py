"""omnia-infer's API contract: stdlib dataclasses, a codec and a small HTTP client.

Stdlib only, and importable with nothing of the gateway beside it: this package plus
``omnia_infer/__init__.py`` (which holds ``__version__``) is what Omnia's add-on vendors, into an
interpreter that cannot take FastAPI, httpx or any other third-party dependency. It imports only
the stdlib and itself; the gateway imports it for the shared schemas, never the other way
(``tests/architecture/test_client.py``).

    api_paths.py   ApiPaths: every HTTP path, one place
    codec.py       Codec: decode(cls, data) / encode(obj), tolerant, recursive dataclasses
    errors.py      ErrorCode, ErrorBody, InferError
    transport.py   Transport (Protocol), UrllibTransport, JsonExchange
    inference.py   InferClient: the ``/v1`` surface
    admin.py       AdminClient: the ``/admin`` surface
    streaming/     WebSocket; TranscriptStream: a live transcription (1.5); ActivityStream: where
                   a live recording is speech (1.7)
    schemas/       every request/response shape, by area
"""

from __future__ import annotations

from omnia_infer.client.admin import AdminClient
from omnia_infer.client.errors import ErrorBody, ErrorCode, InferError
from omnia_infer.client.inference import InferClient
from omnia_infer.client.transport import Transport, TransportResponse, UrllibTransport

__all__ = ["AdminClient", "ErrorBody", "ErrorCode", "InferClient", "InferError", "Transport",
           "TransportResponse", "UrllibTransport"]
