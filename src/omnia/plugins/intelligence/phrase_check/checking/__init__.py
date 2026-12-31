"""Phrase Check's checking: a phrase in, a correction out, the model asked at most once.

* :mod:`.checker` — :class:`PhraseChecker`: prompt, provider and parse, in that order,
  behind the cache; the provider arrives as an argument, so a test drives it with a fake;
* :mod:`.cache` — :class:`CacheKey`, what makes two phrases one question; the answers are kept
  by ``core/intelligence/answers``.
"""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.checking.cache import (
    STORE_FILENAME,
    CacheKey,
)
from omnia.plugins.intelligence.phrase_check.checking.checker import (
    PhraseChecker,
    PhraseCheckError,
)

__all__ = [
    "STORE_FILENAME",
    "CacheKey",
    "PhraseCheckError",
    "PhraseChecker",
]
