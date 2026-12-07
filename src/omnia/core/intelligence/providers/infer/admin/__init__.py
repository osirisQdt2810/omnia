"""One omnia-infer 0.7 endpoint's ``/admin`` surface.

- ``client``: :class:`InferAdmin`, typed ``/admin`` calls and the one way to build them for
  an endpoint (:meth:`InferAdmin.for_endpoint`).
- ``selection_plan``: :class:`SelectionPlan`, a pick merged into what the server serves now.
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
from omnia.core.intelligence.providers.infer.admin.selection_plan import (
    LIST_KINDS,
    SelectionPlan,
)

__all__ = [
    "LIST_KINDS",
    "InferAdmin",
    "InferRefusedError",
    "NotInferServerError",
    "SelectionPlan",
    "ServerTooOldError",
]
