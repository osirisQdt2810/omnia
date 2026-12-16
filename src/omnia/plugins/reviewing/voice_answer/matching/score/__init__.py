"""The spoken score: how right, how quick, how fluent, and how self-corrected an answer was.

``score = correctness × speed × (1 − hesitation) × (1 − self-correction)``, one class per factor,
composed by ``model.ScoreModel``; the grade bands (``..grading.CoverageGrader``) map it to an
ease.

Modules:

- ``spoken``: ``SpokenAnswer`` (what a spoken answer brings beyond the key-phrase report) and
  ``SpokenScore`` (the factors, the score, the breakdown).
- ``correctness``: ``Correctness``, each key phrase scored, then averaged.
- ``hesitation``: ``HesitationFactor``, fillers, long pauses and stretched sounds beyond one per
  key phrase.
- ``model``: ``ScoreModel``, the factors composed.
- ``options``: ``ScoreOptions``, which factors are on, and their knobs.
- ``self_correction``: ``SelfCorrectionFactor``, what a self-corrected phrase pays.
- ``speed``: ``SpeedFactor``, how quickly the answer started.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.reviewing.voice_answer.matching.score.model import ScoreModel
from omnia.plugins.reviewing.voice_answer.matching.score.options import ScoreOptions
from omnia.plugins.reviewing.voice_answer.matching.score.self_correction import (
    SELF_CORRECTION,
    SELF_CORRECTION_PENALTY,
)
from omnia.plugins.reviewing.voice_answer.matching.score.spoken import (
    CORRECT,
    HESITATION,
    SPEED,
    SpokenAnswer,
    SpokenScore,
)

__all__ = [
    "CORRECT",
    "HESITATION",
    "SELF_CORRECTION",
    "SELF_CORRECTION_PENALTY",
    "SPEED",
    "ScoreModel",
    "ScoreOptions",
    "SpokenAnswer",
    "SpokenScore",
]
