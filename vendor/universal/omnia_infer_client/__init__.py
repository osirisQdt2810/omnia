"""omnia-infer's API contract: stdlib dataclasses, a codec and a small HTTP client.

Stdlib only (``python -I`` with an empty site proves it: ``tests/test_stdlib_only.py``), so this
package is vendored whole into environments — Omnia's add-on among them — that cannot take
FastAPI, httpx or any other third-party dependency. The server distribution (``omnia-infer``)
depends on this package and shares its version number.

    api_paths.py   ApiPaths: every HTTP path, one place
    codec.py       Codec: decode(cls, data) / encode(obj), tolerant, recursive dataclasses
    errors.py      ErrorCode, ErrorBody, InferError
    transport.py   Transport (Protocol), UrllibTransport, JsonExchange
    client.py      InferClient: the ``/v1`` surface
    admin_client.py AdminClient: the ``/admin`` surface
    schemas/       every request/response shape, by area
"""

from __future__ import annotations

from omnia_infer_client.admin_client import AdminClient
from omnia_infer_client.client import InferClient
from omnia_infer_client.errors import ErrorBody, ErrorCode, InferError
from omnia_infer_client.transport import Transport, TransportResponse, UrllibTransport

__version__ = "0.6.4"

__all__ = ["AdminClient", "ErrorBody", "ErrorCode", "InferClient", "InferError", "Transport",
           "TransportResponse", "UrllibTransport", "__version__"]
