"""``GET /v1/models[/{id}]``: what is being served right now — never starts anything.

Holds ``ModelObject``, ``ModelList``.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class ModelObject:
    id: str
    kind: str = ""
    mode: str = ""
    on_gpu: bool = False
    object: str = "model"
    owned_by: str = "omnia-infer"


@dataclasses.dataclass(frozen=True)
class ModelList:
    data: tuple[ModelObject, ...] = ()
    object: str = "list"
