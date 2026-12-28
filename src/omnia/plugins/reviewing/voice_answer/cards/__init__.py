"""What a card is answered with, and how the spoken score is set up (pure).

- ``after_transcribing``: What a card does once a spoken answer is written down, and when
  nothing is heard (:class:`AfterTranscribing`).
- ``match_fields``: The words of the answer-matching settings, and their fields.
- ``note_type_fields``: The card settings (its answer and key phrases fields, stemming, the
  Advanced group) and the choice tables the settings share.
- ``score_setup``: The words of the spoken score's settings, and their fields.
- ``scoring_form``: What the form says of the Scoring method on one page
  (:class:`ScoringFormNotes`: the method in use).
- ``spoken_verdict``: Saying the verdict out loud when the answer shows (its three settings, and
  :class:`SpokenVerdictSetup`, what one card reads of them).
- ``sections``: The groups the settings are drawn in, in the order a take flows, each with its
  one line.

Every field here may differ per note type and card (``per_note_type=True``; the shared Note
types / cards button).

Subpackages: ``answer_way`` (a round's items said or typed), ``item_marks`` (the fields "Hide" hides on the back, marked in the card templates),
``second_round`` (round 2 of saying a word to move on) and ``after_try`` (how a take's result is
told on the back, and when the microphone opens after it).

Pure: no ``aqt``/``anki`` import, except ``item_marks.keeper``, which writes the marks.
"""

from omnia.plugins.reviewing.voice_answer.cards.note_type_fields import (
    ANSWER_LANGUAGES,
    LANGUAGE_LABELS,
    MODE_LABELS,
)

__all__ = [
    "ANSWER_LANGUAGES",
    "LANGUAGE_LABELS",
    "MODE_LABELS",
]
