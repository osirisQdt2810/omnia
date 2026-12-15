"""What one card of a configured note type is set up with (ADR-095).

- ``nothing_heard``: What a hands-free card does when nothing is heard (:class:`NothingHeard`).
- ``note_type_fields``: :class:`NoteTypeFields`, one ticked card's setup (its answer and key
  phrases fields, stemming, language and mode), and the choice tables the settings share.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.reviewing.voice_answer.cards.note_type_fields import (
    ANSWER_LANGUAGES,
    DEFAULT_LANGUAGE,
    LANGUAGE_LABELS,
    MODE_LABELS,
    NoteTypeFields,
)

__all__ = [
    "ANSWER_LANGUAGES",
    "DEFAULT_LANGUAGE",
    "LANGUAGE_LABELS",
    "MODE_LABELS",
    "NoteTypeFields",
]
