"""``GET /admin/jobs[/{id}]``, ``DELETE /admin/jobs/{id}``: long work with progress and cancel."""

from __future__ import annotations

import dataclasses
from typing import Optional


@dataclasses.dataclass(frozen=True)
class Job:
    id: str
    #: ``prepare`` | ``fetch`` | ``selection`` | ``remove`` | ``migrate``.
    kind: str
    #: What it acts on: a model id (prepare/fetch/remove), or "" (selection, migrate).
    target: str
    #: ``queued`` | ``running`` | ``done`` | ``failed`` | ``cancelled``.
    state: str
    #: Monotonic (never goes back), 0..100.
    percent: float = 0.0
    message: str = ""
    error_code: Optional[str] = None
