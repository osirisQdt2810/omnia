"""One spoken answer heard and scored for another feature: :class:`SpokenAnswers` (ADR-124).

A feature that asks a card's question itself, part by part (AnkiVocabulary's wordweb answered
by voice, a blank at a time), needs what Voice Answer already has: this computer's microphone,
the card's speech model and Bias recognition, the answer check, the spoken score, the verdict
clips and the card's own Voice Answer settings. It must not import Voice Answer (ADR-019), and
Voice Answer must not know who asks. So the seam is declared here, in core:

* **the provider** (Voice Answer, while it is on) implements :class:`SpokenAnswers` and
  publishes it under :data:`SPOKEN_ANSWERS` (:meth:`SpokenAnswers.publish`), withdrawing it when
  it is turned off;
* **a consumer** finds it with :meth:`SpokenAnswers.lookup`; ``None`` is the whole answer:
  nothing hears a spoken answer now, and the consumer says so ("needs Voice Answer switched
  on") rather than asking;
* each :meth:`~SpokenAnswers.ask` is ONE turn: the prompt clips said, one answer listened for
  and heard, checked against :class:`ExpectedAnswer` alone, scored, its verdict said when the
  card says verdicts aloud, and then :class:`SpokenOutcome` handed to ``done``, once, on the
  main thread.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

from omnia.core.components.services import lookup, provide, revoke

#: The service name the provider publishes under while it is on.
SPOKEN_ANSWERS = "spoken_answers"

#: The verdicts a turn can end with (Voice Answer's spoken verdict words).
CORRECT = "correct"
INCORRECT = "incorrect"
NO_ANSWER = "no_answer"


@dataclass(frozen=True)
class ExpectedAnswer:
    """What one spoken turn asks for.

    Attributes:
        text: The one answer that counts, as written ("sturdy"); nothing else is accepted.
        prompt: Audio files said, in order, before it listens (absolute paths); none: it
            listens at once.
        context: Text the answer belongs to (the definition), which a Bias recognition level
            that reads context may show the speech model, the answer masked; ``""``: none.
    """

    text: str
    prompt: tuple[str, ...] = ()
    context: str = ""


@dataclass(frozen=True)
class SpokenOutcome:
    """What one spoken turn came to.

    Attributes:
        heard: What was heard (``""``: nothing was said in time).
        score: The answer's spoken score, 0..1 (0 when nothing was heard or it failed).
        verdict: :data:`CORRECT`, :data:`INCORRECT` or :data:`NO_ANSWER`.
        error: Why the turn could not run (no microphone, a failed transcription), shown to
            the learner; ``""`` when it ran.
    """

    heard: str
    score: float
    verdict: str
    error: str = ""

    @classmethod
    def failed(cls, error: str) -> SpokenOutcome:
        """A turn that could not listen or hear: no answer, scored 0, and why."""
        return cls("", 0.0, NO_ANSWER, error)

    @property
    def right(self) -> bool:
        """Whether the answer was the expected one."""
        return self.verdict == CORRECT


class SpokenAnswers(ABC):
    """Hears one spoken answer at a time for the card on screen, and grades it by its bands."""

    #: The name it is published under.
    NAME: ClassVar[str] = SPOKEN_ANSWERS

    @abstractmethod
    def ask(
        self,
        card: Any,
        expected: ExpectedAnswer,
        done: Callable[[SpokenOutcome], None],
    ) -> None:
        """Say the expected answer's prompt, hear one answer on ``card``, then call ``done`` once.

        The answer is heard, checked, scored and its verdict said with the settings ``card``
        reads. While the learner reads something over the card
        (:class:`~omnia.core.reviewer.reading_pause.ReadingPause`) it is not asked, or asked
        again once they are done. Asking again, or :meth:`cancel`, drops the turn running: its ``done`` is then
        never called.
        """

    @abstractmethod
    def cancel(self) -> None:
        """Drop the turn running, if any (the card was left, the feature stopped)."""

    @abstractmethod
    def ease_for(self, card: Any, score: float) -> Optional[int]:
        """The ease ``score`` earns on ``card`` by its grade bands for spoken answers; None
        when ``card``'s spoken answers grade nothing (its press stands)."""

    @abstractmethod
    def bands(self, card: Any) -> str:
        """``card``'s grade bands for spoken answers, in words, for Grading Status."""

    @abstractmethod
    def answers_card(self, note_type: str, card: str) -> bool:
        """Whether the provider itself answers card template ``card`` of ``note_type`` by voice
        now: two features must not both listen on one card."""

    # --- the service --------------------------------------------------------------------
    def publish(self) -> None:
        """Offer this provider to every consumer (replacing an earlier one)."""
        provide(self.NAME, self)

    def withdraw(self) -> None:
        """Stop offering it; harmless when another provider has taken its place."""
        if lookup(self.NAME) is self:
            revoke(self.NAME)

    @classmethod
    def lookup(cls) -> Optional[SpokenAnswers]:
        """The provider offered now, or None (nothing hears spoken answers)."""
        found = lookup(cls.NAME)
        return found if isinstance(found, SpokenAnswers) else None
