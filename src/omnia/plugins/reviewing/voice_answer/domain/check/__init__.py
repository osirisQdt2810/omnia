"""The three tiers of the spoken-answer check, run in the order they can answer (pure).

* :mod:`.coverage` — Tier 1: key-phrase coverage, offline and model-free.
* :mod:`.semantic` — Tier 2: similarity of meaning, from sentence embeddings.
* :mod:`.feedback` — Tier 3: a language model's verdict (prompt and parse).
* :mod:`.checker` — :class:`AnswerChecker`, which runs the tiers switched on.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.domain.check.checker import (
    AnswerChecker,
    meaning_supported,
)
from omnia.plugins.reviewing.voice_answer.domain.check.coverage import (
    CoverageReport,
    KeyPhraseCoverage,
    PhraseResult,
    Stemmer,
    TextNormaliser,
    primary_language,
)
from omnia.plugins.reviewing.voice_answer.domain.check.feedback import (
    Feedback,
    FeedbackError,
    LLMFeedback,
    TextGenerator,
)
from omnia.plugins.reviewing.voice_answer.domain.check.semantic import (
    SemanticSimilarity,
)

__all__ = [
    "AnswerChecker",
    "CoverageReport",
    "Feedback",
    "FeedbackError",
    "KeyPhraseCoverage",
    "LLMFeedback",
    "PhraseResult",
    "SemanticSimilarity",
    "Stemmer",
    "TextGenerator",
    "TextNormaliser",
    "meaning_supported",
    "primary_language",
]
