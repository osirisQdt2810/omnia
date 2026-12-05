"""Phrase Check's domain: what a correction is, what the model is asked, what a card shows.

Pure: no HTTP, no provider, no ``aqt``/``anki``.

* :mod:`.correction` — a :class:`Correction` and its :class:`Fix` list, parsed from a model's
  answer, and which words of the rewrite are new;
* :mod:`.prompt` — the prompt and the answer's shape, per register and language;
* :mod:`.card` — the note type a saved correction becomes, and the card it renders as;
* :mod:`.payload` — a correction as the clippers render it.
"""

from __future__ import annotations

from omnia.plugins.intelligence.phrase_check.domain.card import (
    FIELDS,
    NOTE_TYPE_NAME,
    note_fields,
)
from omnia.plugins.intelligence.phrase_check.domain.correction import (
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
from omnia.plugins.intelligence.phrase_check.domain.payload import as_payload
from omnia.plugins.intelligence.phrase_check.domain.prompt import (
    LANGUAGE_CHOICES,
    language_name,
)

__all__ = [
    "DEFAULT_FIXES_SHOWN",
    "FIELDS",
    "LANGUAGE_CHOICES",
    "MAX_FIXES_SHOWN",
    "MODES",
    "NOTE_TYPE_NAME",
    "SPOKEN",
    "WRITTEN",
    "Correction",
    "CorrectionError",
    "Fix",
    "as_payload",
    "highlight",
    "language_name",
    "note_fields",
    "parse",
]
