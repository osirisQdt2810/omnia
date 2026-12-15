"""``GET /admin/models[/{id}]``, ``POST .../prepare``, ``POST .../fetch``,
``DELETE /admin/models/{id}``.

No ``engine`` field (D6): the learner and Omnia name a model and a mode, never an engine.
``diagnostics=true`` (admin only) adds ``backend`` to :class:`ModelModeState`.

Any token may list; a token without the ``admin`` scope sees only what it can use: each model's
modes that are installed and supported, and no model left with none (``can_manage`` false).

Holds ``BackendInfo``, ``SpeedInfo``, ``ModelModeState``, ``LibraryModel``, ``DiskUsage``,
``LibraryListing``, ``PrepareRequest``, ``FetchRequest``.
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
class SpeedInfo:
    """How fast a text model runs on this server (1.1): estimated from its hardware before any
    download, measured once an engine was calibrated here."""

    #: Decoded tokens a second, one request at a time.
    tokens_per_second: float = 0.0
    #: Prompt tokens a second; 0 when unknown.
    prompt_tokens_per_second: float = 0.0
    #: ``estimated`` | ``measured``.
    source: str = ""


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
    #: Whether this server can run it in this mode: offered, available here, and its engine's
    #: env prepared. What an admin may download it for.
    supported: bool = False
    #: Whether its weights for this mode are on disk. ``supported`` and ``installed``: a request
    #: naming it in this mode loads it.
    installed: bool = False
    #: ``absent`` | ``downloading`` | ``present``.
    weights: str = "absent"
    #: What a download of its weights for this mode takes.
    weights_mib: int = 0
    job_id: Optional[str] = None
    #: Running in this mode right now.
    loaded: bool = False
    #: Where it runs while loaded ("nvidia:0", "cpu:0"); "" when not loaded.
    device: str = ""
    #: The share of its weights kept in system RAM instead of on its GPU, 0..1, while loaded.
    offload: float = 0.0
    #: The tokens one request may hold in this mode, prompt and output together (the same as
    #: ``/v1/models``' ``context_tokens``); 0 for a kind with none, or no engine for it here.
    context_tokens: int = 0
    #: A text model's context as configured for this mode (``[context."<id>"]`` over the
    #: catalog's): the tokens of the whole server process, shared out over ``parallel``
    #: requests at once, and how its KV cache is stored (``f16``, ``q8_0``, ``q4_0``). 0 and ""
    #: for a kind with none, or no engine for it here.
    ctx_size: int = 0
    parallel: int = 0
    kv_cache_type: str = ""
    filtered: bool = False
    backend: Optional[BackendInfo] = None
    #: A text model's speed here (1.1); None for another kind, a server older than 1.1, or a
    #: device nothing is known about. ``viable`` false with a speed: too slow here.
    speed: Optional[SpeedInfo] = None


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
    #: What its weights folder holds on disk right now: what removing its weights frees.
    installed_mib: int = 0
    #: What a request to it can use (1.2; ``ModelObject.capabilities``); empty from an older
    #: server.
    capabilities: tuple[str, ...] = ()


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
    #: Whether the asking token may download, prepare and remove (its ``admin`` scope).
    can_manage: bool = False


@dataclasses.dataclass(frozen=True)
class PrepareRequest:
    modes: tuple[str, ...]


@dataclasses.dataclass(frozen=True)
class FetchRequest:
    """``POST /admin/models/{id}/fetch``: download its weights for ``mode`` (``cpu``/``gpu``).
    Its engine's env must be prepared for that mode first (``409 model_not_prepared``)."""

    mode: str
