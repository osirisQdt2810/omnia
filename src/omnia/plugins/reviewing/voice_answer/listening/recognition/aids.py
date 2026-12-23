"""What a hint may ask beyond the speech model (:class:`HintAids`, pure).

Two levels need more than the speech model: Sound-alikes asks for the words that sound like the
answer, and the Acoustic check asks the Scoring model to weigh the take (by sounds, its whole
:class:`~omnia.core.intelligence.providers.infer.hearing.ScoreSheet`: what a phoneme model heard,
and each candidate's phonemes). All come from the
learner's endpoints through the provider hub (omnia-infer 1.3, 1.4), built once per enable from
Voice Answer's own settings, and each call blocks (a hint runs them off the Qt thread). A note
type or card with a Scoring model of its own (ADR-115) is given the same aids with that model
(:meth:`HintAids.scoring_with`). With none chosen (By words), a Whisper speech model on one of the
learner's endpoints scores too (:meth:`HintAids.scoring_by_default`): its endpoint already has
the take. A Scoring model on another endpoint than the speech model uploads every checked take a
second time; :meth:`HintAids.endpoints_apart` names the two, for the log.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.core.components.config.models import custom_provider_label
from omnia.core.intelligence.providers.infer.hearing.score_sheet import ScoreSheet
from omnia.core.intelligence.providers.presets import AIChoice

#: A speech model that scores by words: every Whisper and Distil-Whisper model (omnia-infer's
#: catalog lists ``score`` for each).
_SCORES = re.compile(r"whisper")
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
        scoring: The Scoring model choice the scorer and the sheet were built for.
        preset_speech: Voice Answer's own speech model (its AI preset; blank: Omnia's
            default), asked when a note type's or card's names none.
    """

    sound_alikes: Optional[SoundAlikeLookup] = None
    scorer: Optional[TranscriptScoring] = None
    sheet: Optional[SheetScoring] = None
    scorers: Optional[Callable[[AIChoice], Optional[SheetScoring]]] = None
    scoring: AIChoice = field(default_factory=AIChoice)
    preset_speech: Optional[Callable[[], AIChoice]] = None

    def speech(self, own: AIChoice) -> AIChoice:
        """The speech model a take is heard with: ``own`` (a note type's or card's), else
        Voice Answer's own choice (blank: Omnia's default, not known here)."""
        if own.provider:
            return own
        return self.preset_speech() if self.preset_speech else AIChoice()

    def scoring_by_default(self, speech: AIChoice, by_sounds: bool) -> HintAids:
        """These aids, scoring with ``speech`` itself when no Scoring model is chosen, the
        method is By words and ``speech`` is a Whisper model (every one scores): its endpoint
        already has the take, so nothing is uploaded twice."""
        chosen = self.scoring.provider and self.scoring.model
        if chosen or by_sounds or not custom_provider_label(speech.provider):
            # Only an endpoint of the learner's own scores (omnia-infer's /v1/audio/score).
            return self
        if not _SCORES.search(speech.model.lower()):
            return self
        return self.scoring_with(speech)

    def endpoints_apart(self, speech: AIChoice) -> Optional[tuple[str, str]]:
        """``(speech endpoint, scoring endpoint)`` when the Scoring model is on another
        endpoint than the speech model ``speech`` (:meth:`speech`): every checked take is then
        uploaded twice, once to each. None when they share one, or either is not known.
        """
        scoring, heard = self.scoring.provider, speech.provider
        if not scoring or not heard or scoring == heard:
            return None
        return heard, scoring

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

        def preset_speech() -> AIChoice:
            # A hub without per-feature presets (an unscoped one) names none.
            choice = getattr(providers(), "preset_choice", None)
            found = choice("stt") if callable(choice) else None
            return found if isinstance(found, AIChoice) else AIChoice()

        return cls(
            sound_alikes, scorers=scorers, preset_speech=preset_speech
        ).scoring_with(settings.scoring_choice())

    def scoring_with(self, choice: AIChoice) -> HintAids:
        """These aids with the Scoring model ``choice`` (a note type's or card's), or as they
        are when they cannot build one."""
        if self.scorers is None:
            return self
        sheet = self.scorers(choice)
        return replace(self, scorer=_scores_of(sheet), sheet=sheet, scoring=choice)


def _scores_of(sheet: Optional[SheetScoring]) -> Optional[TranscriptScoring]:
    """The numbers alone of ``sheet``'s answers (None: no Scoring model)."""
    if sheet is None:
        return None
    weigh = sheet

    def scorer(audio: bytes, candidates: Sequence[str], language: str) -> list[float]:
        return [float(score) for score in weigh(audio, candidates, language).scores]

    return scorer
