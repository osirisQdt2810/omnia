"""The Pronunciation check's "did I say it right?" loop: Fit to the answer, and ↻ Try again.

Each result card shows, under what was heard, how well the take fits the answer next to what
the speech model heard, weighed by Voice Answer's Scoring model (omnia-infer's ``POST
/v1/audio/score``), and the panel records a new take without being left.

- ``targets``: :class:`FitTargets`, what one transcript is weighed against (the answer, or each
  key phrase of a long one) and :class:`FitMeter`, what the scores say of a target (pure).
- ``report``: :class:`FitReport`, a card's ``fit`` block: each meter's share, band, line,
  marked letters and, in Sounds mode, the sound heard otherwise (pure).
- ``scoring``: :class:`FitScoring`, each transcript of one take weighed once, off the Qt thread
  (:class:`FitAnswer`: what the take is weighed against).
- ``retake``: :class:`Retake`, ↻ Try again: a new take recorded in the panel.
- ``levels``: :class:`FitLevels`, the take's card's level picker: the same take heard at each
  Bias recognition from the card's settings as they read now (:class:`CardLevels`: what they are
  read through).
- ``card``: :class:`CheckCard`, the card's own speech and Scoring models (ADR-115) and its
  level picker, as the check uses them.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.feedback.fit.card import CheckCard
from omnia.plugins.reviewing.voice_answer.feedback.fit.levels import (
    CardLevels,
    FitLevels,
)
from omnia.plugins.reviewing.voice_answer.feedback.fit.report import FitReport
from omnia.plugins.reviewing.voice_answer.feedback.fit.retake import Retake
from omnia.plugins.reviewing.voice_answer.feedback.fit.scoring import (
    FitAnswer,
    FitScoring,
)
from omnia.plugins.reviewing.voice_answer.feedback.fit.targets import (
    FitMeter,
    FitTargets,
)

__all__ = [
    "CardLevels",
    "CheckCard",
    "FitAnswer",
    "FitLevels",
    "FitMeter",
    "FitReport",
    "FitScoring",
    "FitTargets",
    "Retake",
]
