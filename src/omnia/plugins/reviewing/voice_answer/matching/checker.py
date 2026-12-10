"""Runs the three tiers of the spoken-answer check in the order they can answer (pure).

Tier 1 (:class:`.coverage.KeyPhraseCoverage`) is instant and always runs. Tiers 2 and 3 block
(a local model, a remote LLM) and are switched on separately; the controller runs each one off
the main thread and merges its result into what is already on screen, so the learner sees the
key phrases at once and the slower verdicts as they arrive. The slow tiers' collaborators are
built lazily through injected factories, so a learner who never turns a tier on never builds
its client, and a test passes fakes.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from omnia.core.intelligence.providers.base import Embedder
from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    CoverageReport,
    KeyPhraseCoverage,
    primary_language,
)
from omnia.plugins.reviewing.voice_answer.matching.llm_feedback import (
    LLMFeedback,
    TextGenerator,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.semantic import (
    SemanticSimilarity,
    reads_every_language,
)

if TYPE_CHECKING:
    # Only the annotation: the domain does not load the plugin's settings model.
    from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings


class AnswerChecker:
    """The configured tiers, for one settings snapshot.

    Args:
        settings: Which tiers are on, and their thresholds.
        embedder: Builds Tier 2's vector source (only called when Tier 2 runs).
        llm: Builds Tier 3's text generator (only called when Tier 3 runs).
        embedding_model: The id of the sentence-embedding model Tier 2 would reach now
            (``""``: not known), which decides the languages it reads.
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        *,
        embedder: Callable[[], Embedder],
        llm: Callable[[], TextGenerator],
        embedding_model: Callable[[], str] = lambda: "",
    ) -> None:
        self._settings = settings
        self._embedder = embedder
        self._llm = llm
        self._embedding_model = embedding_model

    @property
    def wants_feedback(self) -> bool:
        """Whether Tier 3 is switched on."""
        return self._settings.llm_feedback

    def wants_meaning(self, language: str) -> bool:
        """Whether Tier 2 runs for an answer in ``language``: switched on, and its model reads
        that language (English, or any with a multilingual model)."""
        if not self._settings.semantic_check:
            return False
        return meaning_supported(language, self._embedding_model())

    def first(
        self, transcript: str, answer: ModelAnswer, language: str = ""
    ) -> Optional[CoverageReport]:
        """Tier 1's report, or None when the note has nothing to compare with."""
        if answer.is_empty():
            return None
        coverage = KeyPhraseCoverage(
            self._settings.phrase_threshold, language, stem=answer.stem
        )
        return coverage.check(transcript, answer)

    def meaning(
        self, report: CoverageReport, transcript: str, answer: ModelAnswer
    ) -> CoverageReport:
        """Tier 2: ``report`` extended with similarity and accepted paraphrases (blocking).

        Raises:
            ProviderError: When the embedding endpoint is unavailable.
        """
        checker = SemanticSimilarity(
            self._embedder(), self._settings.semantic_threshold
        )
        return checker.extend(report, transcript, answer)

    def feedback(
        self,
        report: CoverageReport,
        transcript: str,
        answer: ModelAnswer,
        question: str = "",
    ) -> CoverageReport:
        """Tier 3: ``report`` with the language model's verdict attached (blocking).

        Raises:
            ProviderError: When the provider fails.
            FeedbackError: When its reply cannot be read.
        """
        verdict = LLMFeedback(self._llm()).check(transcript, answer, question=question)
        return replace(report, feedback=verdict)


def meaning_supported(language: str, model: str = "") -> bool:
    """Whether Tier 2's ``model`` reads ``language``.

    English always; any language once the chosen model is a multilingual one
    (:func:`.semantic.reads_every_language`). Omnia's English MiniLM (all-MiniLM-L6-v2), or a
    model it does not know, reads English only.
    """
    return primary_language(language) in ("", "en") or reads_every_language(model)
