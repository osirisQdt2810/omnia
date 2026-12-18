"""What a hint may ask beyond the speech model (:class:`HintAids`, pure).

Two levels need more than the speech model: Sound-alikes asks for the words that sound like the
answer, and the Acoustic check asks the Scoring model to weigh the take. Both come from the
learner's endpoints through the provider hub (omnia-infer 1.3), built once per enable from
Voice Answer's own settings, and each call blocks (a hint runs them off the Qt thread).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Optional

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
    """

    sound_alikes: Optional[SoundAlikeLookup] = None
    scorer: Optional[TranscriptScoring] = None

    @classmethod
    def of(cls, providers: Callable[[], Any], settings: Any) -> HintAids:
        """The aids over the provider hub ``providers`` returns (asked per call, so a changed
        endpoint applies to the next take), with ``settings``' Scoring model (Voice Answer's
        own; none chosen: no scorer)."""
        provider = str(getattr(settings, "scoring_provider", "") or "")
        model = str(getattr(settings, "scoring_model", "") or "")
        mode = str(getattr(settings, "scoring_mode", "") or "")

        def sound_alikes(word: str, limit: int, language: str) -> Sequence[str]:
            found = providers().sound_alikes().neighbours(word, limit, language)
            return [str(other) for other in found]

        def scorer(
            audio: bytes, candidates: Sequence[str], language: str
        ) -> list[float]:
            built = providers().transcript_scorer(provider, model, mode)
            scores = built.score(audio, candidates, language=language)
            return [float(score) for score in scores]

        return cls(sound_alikes, scorer if provider and model else None)
