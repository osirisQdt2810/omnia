"""``GET /admin/status``, ``POST /admin/warm``/``/stop``.

Holds ``WorkerStatus``, ``DeviceStatus``, ``ServerStatus``, ``WarmRequest``, ``StopRequest``.
"""

from __future__ import annotations

import dataclasses
from typing import Any, Mapping, Optional


@dataclasses.dataclass(frozen=True)
class WorkerStatus:
    model: str
    kind: str
    running: bool
    #: ``cpu`` or ``gpu``: one model may run in both at once, each its own worker.
    mode: str = ""
    #: Where it runs ("nvidia:0", "cpu:0"); None while not running.
    device: Optional[str] = None
    #: The share of its weights kept in system RAM instead of on its GPU, 0..1.
    offload: float = 0.0
    idle_seconds: float = 0.0
    in_flight: int = 0


@dataclasses.dataclass(frozen=True)
class DeviceStatus:
    id: str
    backend: str
    busy: bool = False
    memory_total_mib: int = 0
    memory_used_mib: int = 0


@dataclasses.dataclass(frozen=True)
class ServerStatus:
    version: str
    api: str = "0.8"
    workers: tuple[WorkerStatus, ...] = ()
    devices: tuple[DeviceStatus, ...] = ()
    gpu: Mapping[str, Any] = dataclasses.field(default_factory=dict)
    jobs_running: int = 0
    model_filter: str = ""


@dataclasses.dataclass(frozen=True)
class WarmRequest:
    kinds: Optional[tuple[str, ...]] = None
    models: Optional[tuple[str, ...]] = None


@dataclasses.dataclass(frozen=True)
class StopRequest:
    device: Optional[str] = None
