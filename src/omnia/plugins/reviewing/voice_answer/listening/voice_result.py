"""What one spoken answer produced, for the card it was spoken on (:class:`VoiceResult`)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.language.i18n import tr
from omnia.plugins.reviewing.voice_answer.cards.match_setup import MatchSetup
from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer


@dataclass
class VoiceResult:
    """What one spoken answer produced, for the card it was spoken on.

    Attributes:
        card_id: The card.
        transcript: The cleaned transcript; for an answer the matching strategy found among
            other words (a wrong try before it), only the words that matched.
        confidence: The provider's confidence, when it reports one.
        typed: True once delivered into the typing box (Answer Grading measures the box too;
            the grading order decides whose grade counts). No panel is drawn for it.
        language: The answer's language (its note type's, else the default one, else what
            the provider detected).
        answer: What the transcript is compared with (for a typed one: the box's answer and
            the card's key phrases).
        report: The check's verdict so far (Tier 1, then extended), or None.
        notes: Lines for the panel about a tier that could not run (resolved in
            :meth:`payload`).
        pending: Tiers still running (``"meaning"``, ``"feedback"``).
        heard: The whole transcript, when :attr:`transcript` is only the part that matched
            (shown as a small "heard: …" note); ``""`` otherwise.
        setup: The card's answer matching, which grades the answer (None: the global one).
        grades: Whether Voice Answer measures this answer (its card's "Voice Answer grades
            this note type", key phrases, "Grade spoken answers").
    """

    card_id: int
    transcript: str
    confidence: Optional[float] = None
    typed: bool = False
    language: str = ""
    answer: ModelAnswer = field(default_factory=ModelAnswer)
    report: Optional[CoverageReport] = None
    notes: list[str] = field(default_factory=list)
    pending: set[str] = field(default_factory=set)
    heard: str = ""
    setup: Optional[MatchSetup] = None
    grades: bool = True

    @classmethod
    def taken(
        cls,
        card_id: int,
        text: str,
        confidence: Optional[float],
        *,
        report: Optional[CoverageReport],
        **fields: Any,
    ) -> VoiceResult:
        """The result of ``text``, shown and typed as only the words that answered: an
        answer self-corrected or found among other words is its matched span, and ``text``
        is kept whole in :attr:`heard`."""
        attempt = report.attempt if report is not None else None
        said = attempt.said if attempt is not None else ""
        if not said or said == text:
            return cls(card_id, text, confidence, report=report, **fields)
        return cls(card_id, said, confidence, report=report, heard=text, **fields)

    @property
    def empty(self) -> bool:
        """Nothing was said: a hands-free take heard no answer in time."""
        return not self.transcript

    def payload(self) -> dict[str, Any]:
        """The ``window.omniaVoice`` object (keys are append-only, ADR-026)."""
        return {
            "card_id": self.card_id,
            "transcript": self.transcript,
            "confidence": self.confidence,
            "coverage": self.report.payload() if self.report is not None else None,
            "notes": [tr(note) for note in self.notes],
            "pending": sorted(self.pending),
            "heard": self.heard,
        }
