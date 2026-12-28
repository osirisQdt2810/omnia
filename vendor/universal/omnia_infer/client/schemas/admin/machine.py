"""``GET /admin/machine``: this machine, as :class:`~omnia_infer.core.devices.MachineProbe` reads
it.

Holds ``CpuInfo``, ``GpuInfo``, ``Accelerators``, ``ModeSupportInfo``, ``MachineReport``.
"""

from __future__ import annotations

import dataclasses
from typing import Mapping, Optional


@dataclasses.dataclass(frozen=True)
class CpuInfo:
    cores: int
    model: str = ""
    load_1m: Optional[float] = None


@dataclasses.dataclass(frozen=True)
class GpuInfo:
    backend: str
    index: int
    name: str
    memory_total_mib: int
    memory_used_mib: int = 0
    #: Whether ``[devices] exclusive`` lets a new model start here (0.7.2).
    eligible: bool = True
    #: Why, naming no other user: "in use by another user", "no processes", ...
    eligibility: str = ""


@dataclasses.dataclass(frozen=True)
class Accelerators:
    cuda_driver: Optional[str] = None
    cuda_max: Optional[str] = None
    metal: bool = False
    rocm: bool = False
    vulkan: bool = False


@dataclasses.dataclass(frozen=True)
class ModeSupportInfo:
    supported: bool
    reason_code: str = ""
    reason: str = ""


@dataclasses.dataclass(frozen=True)
class MachineReport:
    os: str
    arch: str
    python: str
    cpu: CpuInfo
    ram_mib: int
    glibc: Optional[str] = None
    gpus: tuple[GpuInfo, ...] = ()
    accelerators: Accelerators = dataclasses.field(default_factory=Accelerators)
    mode_support: Mapping[str, ModeSupportInfo] = dataclasses.field(default_factory=dict)
