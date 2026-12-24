"""Each transcript of one take weighed against the answer, once, off the Qt thread (no ``aqt``).

:class:`FitScoring` belongs to one take's check. A result card asks it for the fit of what its
model heard (:meth:`FitScoring.block`): a transcript weighed before is answered at once (going
back to Words or Sounds, or the same words heard again by a re-check), one never weighed is
sent to the Scoring model off the Qt thread (:meth:`FitScoring.weigh`) while the card says so,
and the panel is drawn again when it comes. A transcript that says every target as it is needs
no score. A new take is a new :class:`FitScoring`.

The Scoring model is Voice Answer's own (Recognition → Scoring model), through the
same :class:`~omnia.plugins.reviewing.voice_answer.listening.recognition.HintAids` scorer the
Acoustic check calls (a Whisper model or, from omnia-infer 1.4, the sounds model, which weighs
each target's phonemes against the take's); with none chosen, every card says where to choose
one instead.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.pronunciation.phonemes import SoundCheck
from omnia.core.language.i18n import message_of
from omnia.plugins.reviewing.voice_answer.feedback.fit.report import FitReport
from omnia.plugins.reviewing.voice_answer.feedback.fit.targets import FitTargets
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HintCard,
    TranscriptScoring,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE, SoundRule

logger = get_logger("voice_answer")

#: Runs ``op`` off the Qt thread: ``(op, on_success, on_failure)``; the callbacks come back on it.
RunAsync = Callable[..., None]


@dataclass(frozen=True)
class FitAnswer:
    """What one take is weighed against.

    Attributes:
        expected: The expected answer as written (several accepted answers one per line).
        key_phrases: The card's key phrases.
        language: The language spoken (``""``: the model detects it).
    """

    expected: str
    key_phrases: tuple[str, ...] = ()
    language: str = ""

    def targets(self, heard: str, sound_rule: SoundRule = DEFAULT_RULE) -> FitTargets:
        """The targets of a transcript, over each accepted answer on its line, two words'
        sounds compared by ``sound_rule``."""
        answers = HintCard(expected=self.expected).answers
        return FitTargets(
            heard,
            answers,
            self.key_phrases,
            language=self.language,
            sound_rule=sound_rule,
        )


@dataclass
class _Weighed:
    #: The scores, once come (None while on their way, or after a failure).
    scores: Optional[Sequence[float]] = None
    error: str = ""


class FitScoring:
    """The fit of each transcript of one take.

    Args:
        scorer: The Scoring model (None: none is chosen).
        run_async: Runs the scoring off the Qt thread.
        audio: The take (read once, on the Qt thread).
        method: The Scoring method in use, named in the block's title (``""``: not named).
        sound_rule: How the card compares two words' sounds.
    """

    def __init__(
        self,
        scorer: Optional[TranscriptScoring],
        run_async: RunAsync,
        audio: bytes,
        method: str = "",
        sound_rule: SoundRule = DEFAULT_RULE,
    ) -> None:
        self._scorer = scorer
        self._run_async = run_async
        self._audio = audio
        self._report = FitReport(method)
        self._sound_rule = sound_rule
        self._weighed: dict[str, _Weighed] = {}

    def empty(self) -> dict[str, Any]:
        """A block with no meter and nothing to say (a level that lacks something says it
        beside it), titled like every block of this take."""
        return self._report.note()

    def block(
        self, answer: FitAnswer, heard: str, sounds: Optional[SoundCheck] = None
    ) -> Optional[dict[str, Any]]:
        """The card's ``fit`` block for transcript ``heard``: its meters, or why there are none
        yet; None with nothing to weigh it against."""
        if not answer.expected.strip() or not heard.strip():
            return None
        if self._scorer is None:
            return self._report.no_scorer()
        targets = answer.targets(heard, self._sound_rule)
        if not targets.needed:
            return self._report.block(targets.meters(), sounds=sounds)
        weighed = self._weighed.get(heard)
        if weighed is None or (weighed.scores is None and not weighed.error):
            return self._report.weighing()
        if weighed.error:
            return self._report.failed(weighed.error)
        return self._report.block(targets.meters(weighed.scores), sounds=sounds)

    def weigh(self, answer: FitAnswer, heard: str, on_done: Callable[[], None]) -> None:
        """Send ``heard``'s candidates to the Scoring model, unless it was weighed or is on its
        way; ``on_done`` once the scores (or a failure) came."""
        scorer = self._scorer
        if scorer is None or not answer.expected.strip() or not heard.strip():
            return
        if heard in self._weighed:
            return
        targets = answer.targets(heard, self._sound_rule)
        if not targets.needed:
            return
        weighed = self._weighed[heard] = _Weighed()
        texts, audio, language = targets.texts, self._audio, answer.language

        def came(scores: Sequence[float]) -> None:
            weighed.scores = [float(score) for score in scores]
            on_done()

        def failed(exc: Exception) -> None:
            logger.warning("voice_answer: fit to the answer failed: %s", exc)
            weighed.error = message_of(exc) or type(exc).__name__
            on_done()

        logger.info("voice_answer: weighing %d candidates for the fit", len(texts))
        self._run_async(lambda: scorer(audio, texts, language), came, failed)
