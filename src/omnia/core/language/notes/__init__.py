"""Language utilities shared by features: deterministic, dictionary-free text transforms.

Three kinds live here, all seams for the same reason — so two features never grow two
subtly different answers to the same question: de-inflection (``word_forms``), the
conversion between a note field's stored markup and the words a person actually wrote
(``text``), and whether a short text is English or Vietnamese (``language_guess``). Everything in here is pure stdlib and must stay free of ``aqt``/``anki`` imports
(and, per the coupling rule, of ``omnia.plugins``) so it unit-tests headless.
"""

from __future__ import annotations

from omnia.core.language.notes.language_guess import LanguageGuess
from omnia.core.language.notes.text import as_field_html, strip_markup
from omnia.core.language.notes.word_forms import (
    DEFAULT_DEINFLECTOR,
    UNAMBIGUOUS_IRREGULAR,
    Deinflector,
    word_boundary_pattern,
    word_variants,
    words_boundary_pattern,
)

__all__ = [
    "DEFAULT_DEINFLECTOR",
    "UNAMBIGUOUS_IRREGULAR",
    "Deinflector",
    "LanguageGuess",
    "as_field_html",
    "strip_markup",
    "word_boundary_pattern",
    "word_variants",
    "words_boundary_pattern",
]
