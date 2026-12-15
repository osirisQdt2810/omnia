"""The token tools every matching strategy shares: a transcript cleaner and a word scorer.

Two small interfaces, so a strategy (:mod:`..strategies`) never re-implements either:
:class:`TokenCleaner` (a text -> answer tokens, hesitations out) and :class:`TokenScorer` (two
words -> how alike, 0..1). Their implementations are :class:`DisfluencyCleaner` and
:class:`FuzzyPhoneticScorer`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.tokens.cleaner import (
    CleanedTranscript,
    DisfluencyCleaner,
    TokenCleaner,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.similarity import (
    ACCEPT,
    FuzzyPhoneticScorer,
    TokenScorer,
    levenshtein_ratio,
)

__all__ = [
    "ACCEPT",
    "CleanedTranscript",
    "DisfluencyCleaner",
    "FuzzyPhoneticScorer",
    "TokenCleaner",
    "TokenScorer",
    "levenshtein_ratio",
]
