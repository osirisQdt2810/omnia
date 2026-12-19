"""What a hint may ask beyond the speech model (:class:`HintAids`, pure).

Two levels need more than the speech model: Sound-alikes asks for the words that sound like the
answer, and the Acoustic check asks the Scoring model to weigh the take (by sounds, its whole
:class:`~omnia.core.intelligence.providers.infer.hearing.ScoreSheet`: what a phoneme model heard,
and each candidate's phonemes). All come from the
learner's endpoints through the provider hub (omnia-infer 1.3, 1.4), built once per enable from
Voice Answer's own settings, and each call blocks (a hint runs them off the Qt thread). A note
type or card with a Scoring model of its own (ADR-115) is given the same aids with that model
(:meth:`HintAids.scoring_with`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any, Optional

from omnia.core.intelligence.providers.infer.hearing.score_sheet import ScoreSheet
from omnia.core.intelligence.providers.presets import AIChoice

#: ``(word, how many, language) -> sound-alikes``: blocking.
SoundAlikeLookup = Callable[[str, int, str], Sequence[str]]
#: ``(audio, candidates, language) -> each candidate's mean log-probability``: blocking.
TranscriptScoring = Callable[[bytes, Sequence[str], str], Sequence[float]]
#: ``(audio, candidates, language) -> the whole score sheet``: blocking.
SheetScoring = Callable[[bytes, Sequence[str], str], ScoreSheet]


@dataclass(frozen=True)
class HintAids:
    """What a hint may ask beyond the speech model, each blocking (off the Qt thread).

    Attributes:
        sound_alikes: The words that sound like a word (omnia-infer's table); None: none here.
        scorer: Candidate transcripts scored against the take by the Scoring model; None: no
            Scoring model is chosen.
        sheet: The same model's whole answer (a phoneme model's phonemes too); None: no
            Scoring model is chosen.
        scorers: Builds the scorer and the sheet of a Scoring model choice (None: it cannot,
            and :meth:`scoring_with` keeps :attr:`scorer` and :attr:`sheet`).
    """

    sound_alikes: Optional[SoundAlikeLookup] = None
    scorer: Optional[TranscriptScoring] = None
    sheet: Optional[SheetScoring] = None
    scorers: Optional[Callable[[AIChoice], Optional[SheetScoring]]] = None

    @classmethod
    def of(cls, providers: Callable[[], Any], settings: Any) -> HintAids:
        """The aids over the provider hub ``providers`` returns (asked per call, so a changed
        endpoint applies to the next take), with ``settings``' Scoring model (Voice Answer's
        settings, read through their ``scoring_choice``; none chosen: no scorer)."""

        def sound_alikes(word: str, limit: int, language: str) -> Sequence[str]:
            found = providers().sound_alikes().neighbours(word, limit, language)
            return [str(other) for other in found]

        def scorers(choice: AIChoice) -> Optional[SheetScoring]:
            if not choice.provider or not choice.model:
                return None

            def sheet(
                audio: bytes, candidates: Sequence[str], language: str
            ) -> ScoreSheet:
                built = providers().transcript_scorer(
                    choice.provider, choice.model, choice.mode
                )
                return built.weigh(audio, candidates, language=language)

            return sheet

        return cls(sound_alikes, scorers=scorers).scoring_with(
            settings.scoring_choice()
        )

    def scoring_with(self, choice: AIChoice) -> HintAids:
        """These aids with the Scoring model ``choice`` (a note type's or card's), or as they
        are when they cannot build one."""
        if self.scorers is None:
            return self
        sheet = self.scorers(choice)
        return replace(self, scorer=_scores_of(sheet), sheet=sheet)


def _scores_of(sheet: Optional[SheetScoring]) -> Optional[TranscriptScoring]:
    """The numbers alone of ``sheet``'s answers (None: no Scoring model)."""
    if sheet is None:
        return None
    weigh = sheet

    def scorer(audio: bytes, candidates: Sequence[str], language: str) -> list[float]:
        return [float(score) for score in weigh(audio, candidates, language).scores]

    return scorer
