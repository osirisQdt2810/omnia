"""The default strategy: hesitation-tolerant, with an anti-guessing check.

:class:`TolerantMatch` (``tolerant_match``), registered as ``tolerant``.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.strategies.tolerant.tolerant_match import (
    TolerantMatch,
)

__all__ = ["TolerantMatch"]
