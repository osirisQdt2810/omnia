"""A phrase or sentence target, aligned over what was said.

:class:`PhraseAlignment` (``phrase_alignment``), the target matcher for phrases.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.strategies.phrase.phrase_alignment import (
    PhraseAlignment,
)

__all__ = ["PhraseAlignment"]
