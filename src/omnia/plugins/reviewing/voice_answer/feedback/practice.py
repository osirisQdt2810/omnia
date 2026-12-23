"""Voice Answer lent to another feature's spoken practice: :class:`SpokenPractice`.

Conversation View's "Practise the whole conversation" asks a whole interview aloud, one step
after another, outside any card's own answer. It needs what Voice Answer already has: this
computer's chosen microphone, the learner's speech model and endpointing, and the key-phrase
check. So Voice Answer publishes them, while it is on, under :data:`CAPABILITY` (ADR-019): the
other feature finds them by name, and finds nothing once Voice Answer is off. A turn is heard by
the speech model of the card on screen (its note type's or card's own, ADR-115).

It also SCORES what another feature heard (:meth:`SpokenPractice.score`): the spoken score's
formula (correctness × speed × (1 − hesitation) × (1 − self-correction), ADR-103/105) on a
text and its key phrases, so Interview Speaking's step-through grades each part of a long answer
the way Voice Answer grades a whole one, without importing it.

A turn is the speech input seam's dictation (:class:`~omnia.core.intelligence.speech.listening.
DictationPipeline`, built on the hands-free pipeline): it listens, ends on a pause and
transcribes. Voice Answer's own take is dropped first, so one microphone never serves two at
once. Nothing here grades or answers a card.

No ``aqt`` import: the parts that touch Anki are handed in, or reached through
``anki_compat``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any, Optional

from omnia.core.intelligence.speech.listening import (
    DictationPipeline,
    Endpointing,
    TurnUpdate,
)
from omnia.core.intelligence.speech.listening.pipelines.dictation import (
    LISTENING,
    RECORDING,
)
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.matching.judging import Judgement
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.score import (
    SELF_CORRECTION,
    ScoreModel,
    SpokenAnswer,
)

#: The name Voice Answer publishes its practice under while it is on.
CAPABILITY = "voice_answer.practice"
#: An interview answer is longer than a card's: at least this long to start, and to speak.
_START_MS = 15_000
_SPEAK_MS = 180_000


class SpokenPractice:
    """One spoken turn at a time, and the key-phrase check of what was said.

    Args:
        dictation: Builds the turn (Voice Answer's microphone, speech model, endpointing);
            called once, on the first listen.
        check: Voice Answer's first check tier: ``(transcript, ModelAnswer, language)`` to a
            report with ``phrases`` (or None with nothing to compare).
        language: The language answers are spoken in (``""``: detected).
        before: Drops Voice Answer's own take in progress.
        model: The spoken score's factors, by Voice Answer's settings (None: no score).
    """

    def __init__(
        self,
        dictation: Callable[[], DictationPipeline],
        check: Callable[[str, ModelAnswer, str], Any],
        language: str = "",
        before: Callable[[], None] = lambda: None,
        model: Optional[ScoreModel] = None,
    ) -> None:
        self._dictation = dictation
        self._check = check
        self._language = language
        self._before = before
        self._model = model
        self._turn: Optional[DictationPipeline] = None

    @classmethod
    def of(
        cls,
        settings: Any,
        *,
        recorder: Any,
        listener: Any,
        transcriber: Callable[..., Any],
        check: Callable[[str, ModelAnswer, str], Any],
        before: Callable[[], None],
        model: Optional[ScoreModel] = None,
        pin: Callable[[], Mapping[str, str]] = dict,
    ) -> SpokenPractice:
        """Voice Answer's practice, on its own recorder and live input (its microphone).

        The endpointing is the learner's (pause, sensitivity, noise handling), with room
        for an interview answer: :data:`_START_MS` to start, :data:`_SPEAK_MS` to speak.
        Each turn is heard by ``transcriber(**pin())``: the speech model of the card on
        screen, its note type's or card's own (ADR-115), else ``{}`` (Voice Answer's).
        """
        timings = Endpointing.from_settings(settings)
        endpointing = replace(
            timings,
            start_timeout_ms=max(timings.start_timeout_ms, _START_MS),
            max_speech_ms=max(timings.max_speech_ms, _SPEAK_MS),
        )
        language = str(getattr(settings, "language", "") or "")

        def background(op: Any, on_done: Any, on_failed: Any, label: Any) -> None:
            anki_compat.run_in_background(
                op,
                on_success=on_done,
                on_failure=on_failed,
                label=label,
                uses_collection=False,
            )

        return cls(
            lambda: DictationPipeline(
                recorder=recorder,
                listener=listener,
                transcriber=lambda: transcriber(**pin()),
                background=background,
                timer=anki_compat.single_shot,
                language=lambda: language,
                endpointing=endpointing,
            ),
            check,
            language,
            before,
            model,
        )

    def listen(self, report: Callable[[dict[str, Any]], None]) -> None:
        """Start a turn; ``report`` gets each update (``{phase, text, done, error, note}``)."""
        self._before()
        if self._turn is None:
            self._turn = self._dictation()
        self._turn.cancel()
        self._turn.press(lambda update: report(self.payload(update)))

    def stop(self) -> None:
        """End the turn early: what was said so far is transcribed."""
        if self._turn is not None and self._turn.phase in (LISTENING, RECORDING):
            self._turn.press(lambda _update: None)

    def cancel(self) -> None:
        """Drop the turn in progress; nothing is transcribed or reported."""
        if self._turn is not None:
            self._turn.cancel()

    def check(
        self, transcript: str, answer: str, key_phrases: Sequence[str]
    ) -> list[dict[str, Any]]:
        """Which of ``key_phrases`` ``transcript`` covered: ``[{phrase, covered}]``."""
        model = ModelAnswer(answer, tuple(key_phrases))
        report = self._check(transcript, model, self._language)
        phrases = getattr(report, "phrases", ()) if report is not None else ()
        return [{"phrase": p.phrase, "covered": p.covered} for p in phrases]

    def score(
        self,
        transcript: str,
        answer: str,
        key_phrases: Sequence[str],
        latency_s: Optional[float] = None,
    ) -> Optional[dict[str, Any]]:
        """The spoken score of ``transcript`` as an answer to ``answer``, by its key phrases.

        Voice Answer's own formula and knobs: the key-phrase check (or the answer matched as a
        whole, whichever is higher), then speed (from ``latency_s``, the seconds before the
        first sound; None: not measured), hesitation and self-correction.

        Returns:
            ``{score, correctness, phrases: [{phrase, covered}], breakdown}``, or None when
            there is nothing to grade by (no key phrases and an answer too long to match whole)
            or no score model.
        """
        if self._model is None:
            return None
        model = ModelAnswer(answer, tuple(key_phrases))
        report = self._check(transcript, model, self._language)
        if report is None or Judgement.of(report).correctness is None:
            return None
        spoken = SpokenAnswer(transcript, self._language, latency_s=latency_s)
        result = self._model.score(report, spoken)
        return {
            "score": result.score,
            "correctness": result.correctness,
            "phrases": [
                {"phrase": p.phrase, "covered": p.covered} for p in report.phrases
            ],
            "breakdown": result.breakdown(SELF_CORRECTION),
        }

    @staticmethod
    def payload(update: TurnUpdate) -> dict[str, Any]:
        """A turn's update, JSON-ready."""
        return {
            "phase": update.phase,
            "text": update.text,
            "done": update.done,
            "error": update.error,
            "note": update.note,
        }
