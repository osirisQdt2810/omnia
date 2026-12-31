"""Translate's translating: a selection in, its translation out, the model asked at most once.

* :mod:`.selection` — :class:`SelectionTranslator`: the limits, the cache, the provider, in that
  order; the provider hub arrives as an argument, so a test drives it with a fake;
* :mod:`.question` — :class:`TranslationQuestion`, what makes two selections one question.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.plugins.intelligence.translate.translating.question import (
    STORE_FILENAME,
    TranslationQuestion,
)
from omnia.plugins.intelligence.translate.translating.selection import (
    MAX_CHARACTERS,
    SelectionTranslator,
    TranslateError,
)

__all__ = [
    "MAX_CHARACTERS",
    "STORE_FILENAME",
    "SelectionTranslator",
    "TranslateError",
    "TranslationQuestion",
]
