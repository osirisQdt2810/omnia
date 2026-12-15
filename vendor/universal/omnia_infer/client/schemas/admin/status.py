"""``GET /admin/status``, ``POST /admin/warm``/``/stop``.

Holds ``ReplicaStatus``, ``WorkerStatus``, ``DeviceStatus``, ``ServerStatus``, ``WarmRequest``,
``StopRequest``.
"""

from __future__ import annotations

import dataclasses
from typing import Any, Mapping, Optional


@dataclasses.dataclass(frozen=True)
class ReplicaStatus:
    """One replica of a model in one mode."""

    #: Where it runs ("nvidia:0"); None while not running.
    device: Optional[str] = None
    #: The loopback port its engine listens on.
    port: int = 0
    running: bool = False
    starting: bool = False
    #: Its load as the gateway counts it: requests in flight, waiting for a slot, and streams.
    in_flight: int = 0
    #: What it was started with, secrets masked; empty while not running, and for a token
    #: without the ``admin`` scope (0.10.1).
    argv: tuple[str, ...] = ()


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
    #: Each replica (one unless ``[replicas."<id>"] max`` allows more); empty from a server
    #: older than 0.10.
    replicas: tuple[ReplicaStatus, ...] = ()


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
    #: What the server ignored in its config and says so, one line each (a ``[context]`` key
    #: the selected engine does not use); empty from a server older than 1.1.3.
    warnings: tuple[str, ...] = ()


@dataclasses.dataclass(frozen=True)
class WarmRequest:
    kinds: Optional[tuple[str, ...]] = None
    models: Optional[tuple[str, ...]] = None


@dataclasses.dataclass(frozen=True)
class StopRequest:
    device: Optional[str] = None
