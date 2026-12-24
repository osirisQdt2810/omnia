"""What "Fit to the answer" weighs for one transcript, and what the scores say of it (pure).

The learner asks "did I say it right?". The Scoring model (omnia-infer's ``POST
/v1/audio/score``) gives each candidate transcript its mean log-probability on the take, so
``exp(answer - heard)`` is how well the audio fits the answer next to what the speech model
heard: 1.0 (or more) fits the answer at least as well, 0.3 fits what was heard far better.

The targets are the ones the Acoustic check weighs (:class:`AcousticCandidates`, the same
candidates and the same reading):

* a short answer (a word, a phrase): the answer itself, one meter (the best of several
  accepted answers);
* a long answer with key phrases: one meter per key phrase, each put in place of the stretch
  of the transcript most like it; a key phrase the transcript already says fits at once, one
  nothing in it is like is "not heard";
* a long answer without key phrases: the whole answer, one meter, then one per stretch of the
  answer aligned with the transcript yet heard otherwise, put in its place (the likeliest
  first).

A transcript that already says the answer needs no score: its meter is full at once.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.plugins.reviewing.voice_answer.listening.recognition.acoustic import (
    AcousticCandidates,
    Candidate,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE, SoundRule


@dataclass(frozen=True)
class FitMeter:
    """How well the take fits one target.

    Attributes:
        target: The answer or key phrase, as written.
        heard: What was heard in its place (``""``: the target itself, or nothing like it).
        ratio: How likely the target is next to what was heard, at most 1.0; None: not
            weighed (nothing like it was heard, or the scores have not come).
        phrase: A key phrase or an aligned stretch of a long answer (else the whole answer).
    """

    target: str
    heard: str = ""
    ratio: Optional[float] = None
    phrase: bool = False

    @property
    def said(self) -> bool:
        """Whether the transcript says the target as it is."""
        return not self.heard and self.ratio == 1.0


class FitTargets:
    """The targets of one transcript and the candidates that weigh them.

    Args:
        heard: The transcript, as the speech model wrote it.
        answers: The accepted answers, one per entry.
        key_phrases: The card's key phrases, in the note's order.
        language: The answer's language.
        sound_rule: How the card compares two words' sounds.
    """

    def __init__(
        self,
        heard: str,
        answers: Sequence[str],
        key_phrases: Sequence[str] = (),
        *,
        language: str = "",
        sound_rule: SoundRule = DEFAULT_RULE,
    ) -> None:
        self._candidates = AcousticCandidates(
            heard, answers, key_phrases, language=language, sound_rule=sound_rule
        )
        self._answers = [answer.strip() for answer in answers if answer.strip()]
        # Key phrases have meters of their own only on a long answer, as they are weighed.
        self._phrases = (
            [phrase.strip() for phrase in key_phrases if phrase.strip()]
            if self._candidates.long
            else []
        )

    @property
    def texts(self) -> list[str]:
        """The transcripts the Scoring model is sent, what was heard first."""
        return self._candidates.texts

    @property
    def needed(self) -> bool:
        """Whether any meter waits on a score: none does when every target is said as is or
        nothing like it was heard."""
        return any(meter.ratio is None and meter.heard for meter in self._meters({}))

    def meters(self, scores: Optional[Sequence[float]] = None) -> tuple[FitMeter, ...]:
        """A meter per target, read from ``scores`` (one per :attr:`texts`; None: not come)."""
        rated = self._candidates.rated(scores) if scores else []
        return self._meters({candidate: ratio for ratio, candidate in rated})

    def _meters(self, ratios: dict[Candidate, float]) -> tuple[FitMeter, ...]:
        if self._phrases:
            return tuple(self._phrase_meter(phrase, ratios) for phrase in self._phrases)
        answer = self._answer_meter(ratios)
        if any(meter.said for meter in answer):
            return answer
        return answer + self._stretch_meters(ratios)

    def _phrase_meter(self, phrase: str, ratios: dict[Candidate, float]) -> FitMeter:
        if self._candidates.says(phrase):
            return FitMeter(phrase, ratio=1.0, phrase=True)
        weighed = [c for c in self._candidates.candidates if c.phrase == phrase]
        if not weighed:
            return FitMeter(phrase, phrase=True)
        candidate = weighed[0]
        return FitMeter(
            phrase, candidate.replaced, _capped(ratios.get(candidate)), phrase=True
        )

    def _answer_meter(self, ratios: dict[Candidate, float]) -> tuple[FitMeter, ...]:
        said = [answer for answer in self._answers if self._says_all(answer)]
        if said:
            return (FitMeter(said[0], ratio=1.0),)
        wholes = [c for c in self._candidates.candidates if c.whole]
        if not wholes:
            return ()
        best = max(wholes, key=lambda candidate: ratios.get(candidate, -1.0))
        return (FitMeter(best.target, best.replaced, _capped(ratios.get(best))),)

    def _stretch_meters(self, ratios: dict[Candidate, float]) -> tuple[FitMeter, ...]:
        """A meter per aligned stretch of the answer weighed, in :attr:`texts`' order."""
        return tuple(
            FitMeter(c.target, c.replaced, _capped(ratios.get(c)), phrase=True)
            for c in self._candidates.candidates
            if c.aligned
        )

    def _says_all(self, answer: str) -> bool:
        """Whether the transcript is the answer, words only (a word more is another one)."""
        heard = AcousticCandidates(self._candidates.heard, [answer])
        return not heard.needed


def _capped(ratio: Optional[float]) -> Optional[float]:
    return None if ratio is None else min(1.0, ratio)
