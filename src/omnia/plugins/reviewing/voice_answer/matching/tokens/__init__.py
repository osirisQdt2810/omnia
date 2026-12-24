"""The token tools every matching strategy shares: a transcript cleaner and a word scorer.

Two small interfaces, so a strategy (:mod:`..strategies`) never re-implements either:
:class:`TokenCleaner` (a text -> answer tokens, hesitations out) and :class:`TokenScorer` (two
words -> how alike, 0..1). Their implementations are :class:`DisfluencyCleaner` and
:class:`FuzzyPhoneticScorer` (with :class:`Homophones`, the short English homophones it lists,
and :class:`Spellings`, one word's British and American spellings);
:class:`SpanScorer` scores words written joined or apart ("lobsterpot", "lobster pot") on one.

Modules:

- ``cleaner``: A text as answer tokens.
- ``homophones``: The short words that sound the same.
- ``similarity``: Two words' score.
- ``spans``: The score of words written joined or apart.
- ``spellings``: One word's British and American spellings.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.sounds import levenshtein_ratio
from omnia.plugins.reviewing.voice_answer.matching.tokens.cleaner import (
    CleanedTranscript,
    DisfluencyCleaner,
    TokenCleaner,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.homophones import Homophones
from omnia.plugins.reviewing.voice_answer.matching.tokens.similarity import (
    ACCEPT,
    FuzzyPhoneticScorer,
    TokenScorer,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.spans import (
    MAX_SPAN,
    SpanScorer,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.spellings import Spellings

__all__ = [
    "ACCEPT",
    "MAX_SPAN",
    "CleanedTranscript",
    "DisfluencyCleaner",
    "FuzzyPhoneticScorer",
    "Homophones",
    "SpanScorer",
    "Spellings",
    "TokenCleaner",
    "TokenScorer",
    "levenshtein_ratio",
]
