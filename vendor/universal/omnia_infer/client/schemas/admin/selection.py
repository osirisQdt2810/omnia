"""``GET/PUT /admin/selection``: what is chosen per kind, and the mode it runs in.

Holds ``ModelChoice``, ``Selection``, ``SelectionUpdate``.
"""

from __future__ import annotations

import dataclasses
from typing import Optional


@dataclasses.dataclass(frozen=True)
class ModelChoice:
    model: str
    mode: str
    runs_on: str = ""
    viable: bool = True
    on_gpu: bool = False
    loaded: bool = False
    #: Already selected, but the server's own filter (D8, OMNIA_INFER_MODELS/[catalog] models)
    #: would no longer offer it — still served, never re-selectable once cleared.
    filtered: bool = False


@dataclasses.dataclass(frozen=True)
class Selection:
    text: Optional[ModelChoice] = None
    stt: tuple[ModelChoice, ...] = ()
    tts: tuple[ModelChoice, ...] = ()
    embeddings: Optional[ModelChoice] = None
    image: Optional[ModelChoice] = None


@dataclasses.dataclass(frozen=True)
class SelectionUpdate:
    """``None`` leaves a kind unchanged; an explicit empty tuple clears every ``stt``/``tts``
    choice. Refused with ``409 model_not_prepared`` / ``400 model_not_offered`` before any
    change (§2.6)."""

    text: Optional[ModelChoice] = None
    stt: Optional[tuple[ModelChoice, ...]] = None
    tts: Optional[tuple[ModelChoice, ...]] = None
    embeddings: Optional[ModelChoice] = None
    image: Optional[ModelChoice] = None
    load: bool = True
