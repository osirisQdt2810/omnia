"""``GET /v1/models[/{id}]``: every model a request may name right now (installed in a mode
this server supports) — listing never starts anything.

Holds ``ModelObject``, ``ModelList``.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class ModelObject:
    id: str
    kind: str = ""
    #: The modes a request may name it in (``X-Omnia-Mode``): ``cpu``, ``gpu`` or both.
    modes: tuple[str, ...] = ()
    #: The modes it is running in right now (a request in one of them answers without a load).
    loaded_modes: tuple[str, ...] = ()
    object: str = "model"
    owned_by: str = "omnia-infer"


@dataclasses.dataclass(frozen=True)
class ModelList:
    data: tuple[ModelObject, ...] = ()
    object: str = "list"
