"""One omnia-infer 0.8 endpoint's ``/admin`` surface.

- ``client``: :class:`InferAdmin`, typed ``/admin`` calls and the one way to build them for
  an endpoint (:meth:`InferAdmin.for_endpoint`).
- ``server_health``: :class:`ServerHealth`, what a server's ``/health`` says it is.
- ``errors``: :class:`InferRefusedError`, :class:`ServerTooOldError`, :class:`NotInferServerError`.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.infer.admin.client import InferAdmin
from omnia.core.intelligence.providers.infer.admin.errors import (
    InferRefusedError,
    NotInferServerError,
    ServerTooOldError,
)

__all__ = [
    "InferAdmin",
    "InferRefusedError",
    "NotInferServerError",
    "ServerTooOldError",
]
