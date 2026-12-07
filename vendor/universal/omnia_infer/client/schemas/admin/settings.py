"""``GET/PUT /admin/settings``: idle timeouts and the request queue's policy.

Holds ``IdlePolicy``, ``QueuePolicy``, ``ServerSettings``.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class IdlePolicy:
    minutes: float = 30.0
    by_device: dict[str, float] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass(frozen=True)
class QueuePolicy:
    depth: int = 16
    timeout_seconds: float = 120.0


@dataclasses.dataclass(frozen=True)
class ServerSettings:
    idle: IdlePolicy = dataclasses.field(default_factory=IdlePolicy)
    queue: QueuePolicy = dataclasses.field(default_factory=QueuePolicy)
