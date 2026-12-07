"""``POST /v1/images/generations``.

Holds ``ImageRequest``, ``ImageData``, ``ImageList``.
"""

from __future__ import annotations

import dataclasses
from typing import Optional


@dataclasses.dataclass(frozen=True)
class ImageRequest:
    model: str
    prompt: str
    n: int = 1
    size: str = "1024x1024"
    response_format: str = "b64_json"


@dataclasses.dataclass(frozen=True)
class ImageData:
    b64_json: Optional[str] = None
    url: Optional[str] = None


@dataclasses.dataclass(frozen=True)
class ImageList:
    data: tuple[ImageData, ...] = ()
    created: int = 0
