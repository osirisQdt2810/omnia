"""What a hint may ask beyond the speech model (:class:`HintAids`, pure).

Two levels need more than the speech model: Sound-alikes asks for the words that sound like the
answer, and the Acoustic check asks the Scoring model to weigh the take. Both come from the
learner's endpoints through the provider hub (omnia-infer 1.3), built once per enable from
Voice Answer's own settings, and each call blocks (a hint runs them off the Qt thread). A note
type or card with a Scoring model of its own (ADR-115) is given the same aids with that model
(:meth:`HintAids.scoring_with`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional

from omnia.core.intelligence.providers.presets import AIChoice

#: ``(word, how many, language) -> sound-alikes``: blocking.
SoundAlikeLookup = Callable[[str, int, str], Sequence[str]]
#: ``(audio, candidates, language) -> each candidate's mean log-probability``: blocking.
TranscriptScoring = Callable[[bytes, Sequence[str], str], Sequence[float]]


@dataclass(frozen=True)
class HintAids:
    """What a hint may ask beyond the speech model, each blocking (off the Qt thread).

    Attributes:
        sound_alikes: The words that sound like a word (omnia-infer's table); None: none here.
        scorer: Candidate transcripts scored against the take by the Scoring model; None: no
            Scoring model is chosen.
        scorers: Builds the scorer of a Scoring model choice (None: it cannot, and
            :meth:`scoring_with` keeps :attr:`scorer`).
    """

    sound_alikes: Optional[SoundAlikeLookup] = None
    scorer: Optional[TranscriptScoring] = None
    scorers: Optional[Callable[[AIChoice], Optional[TranscriptScoring]]] = None

    @classmethod
    def of(cls, providers: Callable[[], Any], settings: Any) -> HintAids:
        """The aids over the provider hub ``providers`` returns (asked per call, so a changed
        endpoint applies to the next take), with ``settings``' Scoring model (Voice Answer's
        settings, read through their ``scoring_choice``; none chosen: no scorer)."""

        def sound_alikes(word: str, limit: int, language: str) -> Sequence[str]:
            found = providers().sound_alikes().neighbours(word, limit, language)
            return [str(other) for other in found]

        def scorers(choice: AIChoice) -> Optional[TranscriptScoring]:
            if not choice.provider or not choice.model:
                return None

            def scorer(
                audio: bytes, candidates: Sequence[str], language: str
            ) -> list[float]:
                built = providers().transcript_scorer(
                    choice.provider, choice.model, choice.mode
                )
                scores = built.score(audio, candidates, language=language)
                return [float(score) for score in scores]

            return scorer

        return cls(sound_alikes, scorers(settings.scoring_choice()), scorers)

    def scoring_with(self, choice: AIChoice) -> HintAids:
        """These aids with the Scoring model ``choice`` (a note type's or card's), or as they
        are when they cannot build one."""
        if self.scorers is None:
            return self
        return replace(self, scorer=self.scorers(choice))
