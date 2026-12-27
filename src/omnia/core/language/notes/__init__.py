"""Language utilities shared by features: dictionary-free text transforms, and a field's items.

Eight kinds live here, all seams for the same reason — so two features never grow two
subtly different answers to the same question: de-inflection (``word_forms``), the
conversion between a note field's stored markup and the words a person actually wrote
(``text``), what a field holds — text, audio or an image (``field_kind``) — the two forms a
field's audio takes (``audio_tag``), whether a short text is English or Vietnamese
(``language_guess``), which block of a card template shows which field
(``template_marks``), the items a field lists (``items``), and a field that holds one row a
line (``tables``). The transforms are
deterministic stdlib code; ``items`` also reads the learner's own Python rules from their
files and runs them (through Omnia's user-code guard), so what it returns is only as
deterministic as those rules. Everything in here must stay free of ``aqt``/``anki`` imports
(and, per the coupling rule, of ``omnia.plugins``) so it unit-tests headless.

Modules:

- ``audio_tag``: :class:`AudioTag`, ``[sound:]`` and HTML5 ``<audio>`` written and read.
- ``card_template``: what a card template's source asks (its ``{{type:…}}`` boxes).
- ``field_kind``: :class:`FieldKind`, the kind of a field's stored value.
- ``items``: a field's items by the learner's rules (:class:`~.items.ItemReader`), the
  splitters and answer pickers behind them, and the learner's own Python rules.
- ``language_guess``: :class:`LanguageGuess`, English or Vietnamese.
- ``tables``: a field's rows and their parts, and a timed line as one.
- ``template_marks``: :class:`~.template_marks.TemplateMarks`, a card's back with its fields'
  blocks marked (``data-omnia-field``), and the blocks that can go with them.
- ``text``: a field's markup as the words a person wrote, and back, and text as compared.
- ``word_forms``: the shared de-inflector.
"""

from __future__ import annotations

from omnia.core.language.notes.audio_tag import AudioTag
from omnia.core.language.notes.field_kind import FieldKind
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
    "AudioTag",
    "Deinflector",
    "FieldKind",
    "LanguageGuess",
    "as_field_html",
    "strip_markup",
    "word_boundary_pattern",
    "word_variants",
    "words_boundary_pattern",
]
