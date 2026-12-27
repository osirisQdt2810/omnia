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

A turn may also be HELD (:meth:`SpokenPractice.hold`): it is heard until the caller says so, so a
pause to think never ends it, and the next one may start while the last is still being
transcribed. Band Estimate hears a whole Speaking test that way.

A turn may be handed over as a RECORDING (:meth:`SpokenPractice.record`), for a feature that
measures how something was said: it asks :meth:`SpokenPractice.model` for the card's speech model
itself, and :meth:`SpokenPractice.says` whether what was heard is the answer by the card's rules.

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
    IDLE,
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


class _HeldTurn:
    """One turn that only its release ends, on a pipeline of its own.

    Args:
        pipeline: Its own, so the turn before it can go on being transcribed.
        report: Gets each update; the last one has ``done`` True.
        ended: Told when the turn has nothing more to say.
    """

    def __init__(
        self,
        pipeline: DictationPipeline,
        report: Callable[[TurnUpdate], None],
        ended: Callable[[_HeldTurn], None],
    ) -> None:
        self._pipeline = pipeline
        self._report = report
        self._ended = ended
        self._over = False

    def press(self) -> None:
        """Open the microphone."""
        self._pipeline.press(self._heard)

    def release(self) -> None:
        """The answer has ended: transcribe it, or drop it when no speech was heard."""
        if self._pipeline.phase == RECORDING:
            self._pipeline.press(self._heard)
        elif self._pipeline.phase == LISTENING:
            self.drop()

    def drop(self) -> None:
        """End it with no text: nothing is transcribed."""
        if self._over:
            return
        self._over = True
        self._pipeline.cancel()
        self._end(TurnUpdate(IDLE, done=True))

    def _heard(self, update: TurnUpdate) -> None:
        if self._over:
            return
        self._over = update.done
        if update.done:
            self._end(update)
        else:
            self._report(update)

    def _end(self, update: TurnUpdate) -> None:
        self._ended(self)
        self._report(update)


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
        held: Builds a turn that no pause ends, one per :meth:`hold` (None: ``dictation``).
        recorded: Builds a turn that ends with its recording (None: nobody can record).
        transcriber: Builds the speech model of the card on screen.
        judge: ``(transcript, answer)``: whether it is the answer on the card on screen.
    """

    def __init__(
        self,
        dictation: Callable[[], DictationPipeline],
        check: Callable[[str, ModelAnswer, str], Any],
        language: str = "",
        before: Callable[[], None] = lambda: None,
        model: Optional[ScoreModel] = None,
        held: Optional[Callable[[], DictationPipeline]] = None,
        recorded: Optional[Callable[[], DictationPipeline]] = None,
        transcriber: Callable[[], Any] = lambda: None,
        judge: Callable[[str, str], bool] = lambda _said, _answer: False,
    ) -> None:
        self._dictation = dictation
        self._check = check
        self._language = language
        self._before = before
        self._model = model
        self._held = held or dictation
        self._recorded = recorded
        self._transcriber = transcriber
        self._judge = judge
        self._turn: Optional[DictationPipeline] = None
        self._recording: Optional[DictationPipeline] = None
        # The held turns still open or being transcribed, oldest first.
        self._holding: list[_HeldTurn] = []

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
        judge: Callable[[str, str], bool] = lambda _said, _answer: False,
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
        held = replace(
            timings,
            start_timeout_ms=_SPEAK_MS,
            end_silence_ms=_SPEAK_MS,
            max_speech_ms=_SPEAK_MS,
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

        def speech_model() -> Any:
            return transcriber(**pin())

        def turn(ends: Endpointing, **how: bool) -> DictationPipeline:
            return DictationPipeline(
                recorder=recorder,
                listener=listener,
                transcriber=speech_model,
                background=background,
                timer=anki_compat.single_shot,
                language=lambda: language,
                endpointing=ends,
                **how,
            )

        return cls(
            lambda: turn(endpointing),
            check,
            language,
            before,
            model,
            # Its start timeout is minutes away: a live stream that sends nothing is found out
            # early instead, and the recording is used whole.
            held=lambda: turn(held, check_input=True),
            recorded=lambda: turn(endpointing, as_audio=True),
            transcriber=speech_model,
            judge=judge,
        )

    def listen(self, report: Callable[[dict[str, Any]], None]) -> None:
        """Start a turn; ``report`` gets each update (``{phase, text, done, error, note}``)."""
        self._before()
        self._drop_recording()
        self._release_held()
        if self._turn is None:
            self._turn = self._dictation()
        self._turn.cancel()
        self._turn.press(lambda update: report(self.payload(update)))

    def hold(self, report: Callable[[dict[str, Any]], None]) -> Callable[[], None]:
        """Hear one answer until the returned function is called; a pause does not end it.

        ``report`` gets what :meth:`listen`'s does, and always a last update with ``done``: the
        transcript, an error, or no text when nothing was said (silence is never transcribed).
        Holding again releases the one before, which keeps its transcript.
        """
        self._before()
        self._drop_recording()
        if self._turn is not None:
            self._turn.cancel()
        self._release_held()
        turn = _HeldTurn(
            self._held(),
            lambda update: report(self.payload(update)),
            self._holding.remove,
        )
        self._holding.append(turn)
        turn.press()
        return turn.release

    def record(self, report: Callable[[dict[str, Any]], None]) -> Callable[[], None]:
        """Record one answer, until a pause or until the returned function is called.

        ``report`` gets what :meth:`listen`'s does, without a transcript: the last update has the
        recording under ``audio`` (WAV bytes), nothing when nothing was said, or an error.
        """
        if self._recorded is None:
            raise RuntimeError("nobody can record here")
        self.cancel()
        self._before()
        turn = self._recording = self._recorded()

        def release() -> None:
            if turn.phase in (LISTENING, RECORDING):
                turn.press(lambda _update: None)

        turn.press(
            lambda update: report({**self.payload(update), "audio": update.audio})
        )
        return release

    def model(self) -> Any:
        """The speech model that hears the card on screen (its note type's or card's own).

        Raises whatever a model that cannot be built raises (no key, an endpoint deleted).
        """
        return self._transcriber()

    def says(self, transcript: str, answer: str) -> bool:
        """Whether ``transcript`` is ``answer`` by the settings of the card on screen."""
        return self._judge(transcript, answer)

    def _drop_recording(self) -> None:
        if self._recording is not None:
            self._recording.cancel()
        self._recording = None

    def _release_held(self) -> None:
        """End the held turn still listening: one microphone serves one turn at a time."""
        for turn in list(self._holding):
            turn.release()

    def stop(self) -> None:
        """End the turn early: what was said so far is transcribed."""
        if self._turn is not None and self._turn.phase in (LISTENING, RECORDING):
            self._turn.press(lambda _update: None)

    def cancel(self) -> None:
        """Drop the turn in progress; nothing is transcribed or reported.

        Every held turn is dropped too, each told that it ended with nothing.
        """
        self._drop_recording()
        if self._turn is not None:
            self._turn.cancel()
        for turn in list(self._holding):
            turn.drop()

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
