"""Phrase Check's wording: what the model is asked, and the correction it answers with.

* :mod:`.prompt` — the prompt and the answer's shape, per register and language;
* :mod:`.correction` — a :class:`Correction` and its :class:`Fix` list, parsed from a model's
  answer, and which words of the rewrite are new;
* :mod:`.payload` — a correction as the clippers render it.

Pure: no HTTP, no provider, no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.wording.correction import (
    DEFAULT_FIXES_SHOWN,
    MAX_FIXES_SHOWN,
    MODES,
    SPOKEN,
    WRITTEN,
    Correction,
    CorrectionError,
    Fix,
    highlight,
    parse,
)
from omnia.plugins.intelligence.phrase_check.wording.payload import as_payload
from omnia.plugins.intelligence.phrase_check.wording.prompt import (
    LANGUAGE_CHOICES,
    language_name,
)

__all__ = [
    "DEFAULT_FIXES_SHOWN",
    "LANGUAGE_CHOICES",
    "MAX_FIXES_SHOWN",
    "MODES",
    "SPOKEN",
    "WRITTEN",
    "Correction",
    "CorrectionError",
    "Fix",
    "as_payload",
    "highlight",
    "language_name",
    "parse",
]
