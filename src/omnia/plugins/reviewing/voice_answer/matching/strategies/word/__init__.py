"""A one-word target, looked for try by try.

:class:`WordScan` (``word_scan``), the target matcher for single words.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.strategies.word.word_scan import (
    WordScan,
)

__all__ = ["WordScan"]
