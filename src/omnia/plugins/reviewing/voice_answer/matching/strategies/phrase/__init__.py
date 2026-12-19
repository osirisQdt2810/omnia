"""A phrase or sentence target, aligned over what was said.

:class:`PhraseAlignment` (``phrase_alignment``), the target matcher for phrases, and the
:class:`AlignedPair` its alignments are made of.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.strategies.phrase.phrase_alignment import (
    AlignedPair,
    PhraseAlignment,
)

__all__ = ["AlignedPair", "PhraseAlignment"]
