"""What one card of a configured note type is set up with (ADR-095).

- ``after_transcribing``: What a card does once a spoken answer is written down, and when
  nothing is heard (:class:`AfterTranscribing`).
- ``match_setup``: How a card's spoken answer is matched and what a repair costs
  (:class:`MatchSetup`).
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
