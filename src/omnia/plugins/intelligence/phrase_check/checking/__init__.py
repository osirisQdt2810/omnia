"""Phrase Check's checking: a phrase in, a correction out, the model asked at most once.

* :mod:`.checker` — :class:`PhraseChecker`: prompt, provider and parse, in that order,
  behind the cache; the provider arrives as an argument, so a test drives it with a fake;
* :mod:`.cache` — :class:`CorrectionCache`, the remembered answers, kept in a file under
  ``user_files/`` rather than the synced config.
"""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.checking.cache import (
    STORE_FILENAME,
    CacheKey,
    CorrectionCache,
    Remembered,
    file_store,
)
from omnia.plugins.intelligence.phrase_check.checking.checker import (
    PhraseChecker,
    PhraseCheckError,
)

__all__ = [
    "STORE_FILENAME",
    "CacheKey",
    "CorrectionCache",
    "PhraseCheckError",
    "PhraseChecker",
    "Remembered",
    "file_store",
]
