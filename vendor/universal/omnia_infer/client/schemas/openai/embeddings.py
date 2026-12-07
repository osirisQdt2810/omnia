"""``POST /v1/embeddings``.

Holds ``EmbeddingRequest``, ``EmbeddingItem``, ``EmbeddingList``.
"""

from __future__ import annotations

import dataclasses
from typing import Any


@dataclasses.dataclass(frozen=True)
class EmbeddingRequest:
    model: str
    input: Any = ()  # a string, or a list of strings


@dataclasses.dataclass(frozen=True)
class EmbeddingItem:
    index: int
    embedding: tuple[float, ...]
    object: str = "embedding"


@dataclasses.dataclass(frozen=True)
class EmbeddingList:
    data: tuple[EmbeddingItem, ...] = ()
    model: str = ""
    object: str = "list"
