"""The token tools every matching strategy shares: a transcript cleaner and a word scorer.

Two small interfaces, so a strategy (:mod:`..strategies`) never re-implements either:
:class:`TokenCleaner` (a text -> answer tokens, hesitations out) and :class:`TokenScorer` (two
words -> how alike, 0..1). Their implementations are :class:`DisfluencyCleaner` and
:class:`FuzzyPhoneticScorer` (with :class:`Homophones`, the short English homophones it lists;
one word's British and American spellings are ``core/language/spelling``'s);
:class:`SpanScorer` scores words written joined or apart ("lobsterpot", "lobster pot") on one.

Modules:

- ``cleaner``: A text as answer tokens.
- ``homophones``: The short words that sound the same.
- ``pieces``: The words of a list typed or said at once, and the same word typed.
- ``similarity``: Two words' score.
- ``spans``: The score of words written joined or apart.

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
from omnia.plugins.reviewing.voice_answer.matching.tokens.pieces import (
    pieces,
    same_spelling,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.similarity import (
    ACCEPT,
    FuzzyPhoneticScorer,
    TokenScorer,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.spans import (
    MAX_SPAN,
    SpanScorer,
)

__all__ = [
    "ACCEPT",
    "MAX_SPAN",
    "CleanedTranscript",
    "DisfluencyCleaner",
    "FuzzyPhoneticScorer",
    "Homophones",
    "SpanScorer",
    "TokenCleaner",
    "TokenScorer",
    "levenshtein_ratio",
    "pieces",
    "same_spelling",
]
