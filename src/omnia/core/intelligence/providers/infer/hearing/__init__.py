"""What an omnia-infer endpoint tells a listener beyond a transcript (omnia-infer 1.3, D48).

- ``scorer``: :class:`InferScorer`, how well one clip fits candidate transcripts
  (``POST /v1/audio/score``, a model whose catalog row says ``score``: a Whisper model, or a
  sounds model from omnia-infer 1.4, which also says what it heard); :class:`ScoreSupport`,
  the endpoints that refused to score this session.
- ``score_sheet``: :class:`ScoreSheet`, one score's numbers, and a sounds model's phonemes.
- ``sound_alikes``: :class:`InferSoundAlikes`, the English words that sound like a word
  (``GET /v1/audio/neighbours``), asked of the learner's endpoints in order and kept per word.

Pure, apart from the HTTP client each builds: no ``aqt``/``anki``. Blocking: call them off the
Qt main thread.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.infer.hearing.score_sheet import ScoreSheet
from omnia.core.intelligence.providers.infer.hearing.scorer import (
    InferScorer,
    ScoreSupport,
)
from omnia.core.intelligence.providers.infer.hearing.sound_alikes import (
    InferSoundAlikes,
)

__all__ = ["InferScorer", "InferSoundAlikes", "ScoreSheet", "ScoreSupport"]
