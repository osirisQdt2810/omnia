"""The strategy that tolerates nothing: today's behaviour, kept selectable.

:class:`ExactMatch` (``exact_match``), registered as ``exact``.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.strategies.exact.exact_match import (
    ExactMatch,
)

__all__ = ["ExactMatch"]
