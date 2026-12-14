"""``GET /admin/jobs[/{id}]``, ``DELETE /admin/jobs/{id}``: long work with progress and cancel."""

from __future__ import annotations

import dataclasses
from typing import Optional


@dataclasses.dataclass(frozen=True)
class Job:
    id: str
    #: ``prepare`` | ``fetch`` | ``remove`` (``calibrate``: ``omnia-infer models calibrate``'s
    #: own, never on the HTTP board).
    kind: str
    #: The model id it acts on.
    target: str
    #: ``queued`` | ``running`` | ``done`` | ``failed`` | ``cancelled``.
    state: str
    #: Monotonic (never goes back), 0..100.
    percent: float = 0.0
    message: str = ""
    error_code: Optional[str] = None
    #: Disk space a ``remove`` job freed (its weights folder, measured before deleting).
    freed_mib: int = 0
