"""One word heard in a recording (:class:`SpokenWord`, pure)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class SpokenWord:
    """One word with its times, in seconds, and how sure the model was of it."""

    text: str
    start: float
    end: float
    sure: Optional[float] = None
