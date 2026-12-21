"""One spoken answer heard and scored for a feature that asks a card's question itself (ADR-124).

- ``answers``: :class:`SpokenAnswers`, the interface a provider (Voice Answer) publishes under
  :data:`SPOKEN_ANSWERS`, what one turn expects (:class:`ExpectedAnswer`) and what it came to
  (:class:`SpokenOutcome`).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.reviewer.spoken_answer.answers import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    SPOKEN_ANSWERS,
    ExpectedAnswer,
    SpokenAnswers,
    SpokenOutcome,
)

__all__ = [
    "CORRECT",
    "INCORRECT",
    "NO_ANSWER",
    "SPOKEN_ANSWERS",
    "ExpectedAnswer",
    "SpokenAnswers",
    "SpokenOutcome",
]
