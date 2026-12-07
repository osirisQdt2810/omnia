"""``GET /admin/engines``: read-only diagnostics, never shown to the learner (D6).

Holds ``EngineModeSupport``, ``EngineInfo``.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class EngineModeSupport:
    supported: bool
    reason_code: str = ""
    reason: str = ""
    backend: str = ""
    installed: bool = False
    disk_mib: int = 0
    used_by: tuple[str, ...] = ()


@dataclasses.dataclass(frozen=True)
class EngineInfo:
    name: str
    kind: str
    label: str
    modes: dict[str, EngineModeSupport]
