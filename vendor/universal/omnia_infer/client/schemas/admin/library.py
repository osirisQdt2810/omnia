"""``GET /admin/models[/{id}]``, ``POST .../prepare``, ``DELETE /admin/models/{id}``.

No ``engine`` field (D6): the learner and Omnia name a model and a mode, never an engine.
``diagnostics=true`` (admin only) adds ``backend`` to :class:`ModelModeState`.

Holds ``BackendInfo``, ``ModelModeState``, ``LibraryModel``, ``DiskUsage``, ``LibraryListing``,
``PrepareRequest``.
"""

from __future__ import annotations

import dataclasses
from typing import Optional


@dataclasses.dataclass(frozen=True)
class BackendInfo:
    """Diagnostics only (``?diagnostics=true``, admin): which engine resolved, and its variant."""

    engine: str
    variant: str = ""


@dataclasses.dataclass(frozen=True)
class ModelModeState:
    #: ``available`` | ``blocked`` | ``no_build`` | ``filtered``.
    availability: str
    reason_code: str = ""
    reason: str = ""
    viable: bool = True
    needs_mib: int = 0
    recommended: bool = False
    default: bool = False
    #: ``not_prepared`` | ``queued`` | ``preparing`` | ``prepared`` | ``update_available`` |
    #: ``failed``. The ENGINE's env for this mode, the same for every model on that engine.
    env: str = "not_prepared"
    env_mib: int = 0
    #: ``absent`` | ``downloading`` | ``present``.
    weights: str = "absent"
    weights_mib: int = 0
    disk_mib: int = 0
    job_id: Optional[str] = None
    served: bool = False
    loaded: bool = False
    filtered: bool = False
    backend: Optional[BackendInfo] = None


@dataclasses.dataclass(frozen=True)
class LibraryModel:
    id: str
    kind: str
    name: str
    licence: str
    size_mib: int
    modes: dict[str, ModelModeState]
    language: str = ""
    voices: tuple[str, ...] = ()
    #: Models differing only by size share a family ("Whisper"); a client shows them as one,
    #: with a size picker. "" from a server older than 0.7.3.
    family: str = ""
    #: This model's size within its family ("small.en"); "" when it is alone in it.
    size_label: str = ""


@dataclasses.dataclass(frozen=True)
class DiskUsage:
    weights_mib: int
    envs_mib: int
    free_mib: int


@dataclasses.dataclass(frozen=True)
class LibraryListing:
    models: tuple[LibraryModel, ...]
    disk: DiskUsage
    model_filter: str = ""


@dataclasses.dataclass(frozen=True)
class PrepareRequest:
    modes: tuple[str, ...]
