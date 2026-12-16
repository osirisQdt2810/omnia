"""What one card of a configured note type is set up with (ADR-095).

- ``after_transcribing``: What a card does once a spoken answer is written down, and when
  nothing is heard (:class:`AfterTranscribing`).
- ``match_fields``: The words of the (global) answer-matching settings, and their fields.
- ``note_type_fields``: :class:`NoteTypeFields`, one ticked card's setup (its answer and key
  phrases fields, stemming, language and mode), and the choice tables the settings share.
- ``score_setup``: The words of the spoken score's settings, and their fields (global only).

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
