"""One spoken answer heard for another feature, on the card on screen: :class:`LentTurn`.

A turn of the core seam (:class:`~omnia.core.reviewer.spoken_answer.SpokenAnswers`), run with
everything Voice Answer hears a card's own answer with, as that card reads its settings:

1. **the prompt**: the asker's clips are said (:class:`~.playback.ClipQueue`);
2. **the listen**: the microphone opens once they have ended; the take ends on a pause, as a
   hands-free answer's does (the card's timings, sensitivity and noise handling);
3. **the hearing**: the card's speech model hears it, hinted by its Bias recognition with the
   ONE expected answer (no key phrases: nothing else counts);
4. **the score**: the answer check's first tier against that answer alone, word forms not
   counted, then the spoken score's formula (correctness × speed × (1 − hesitation) × (1 −
   self-correction)); the spoken verdict says whether it was the answer;
5. **the verdict**: said when the card says verdicts aloud ("Say the verdict"; a right one only
   with "Also say when correct"), then the pause;

and the outcome goes back, once. A failure (no microphone, a failed transcription) ends the turn
with why, never a retry: the asker moves on. :meth:`LentTurn.cancel` drops it quietly.

No ``aqt`` import: the reviewer is reached through the bridge, the player through the queue.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.pipelines import (
    HandsFreePipeline,
    TurnHooks,
)
from omnia.core.intelligence.speech.listening.turn import TurnEvent
from omnia.core.language.i18n import message_of, t
from omnia.core.reviewer.spoken_answer import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    ExpectedAnswer,
    SpokenOutcome,
)
from omnia.plugins.reviewing.voice_answer.cards.spoken_verdict import (
    SpokenVerdictSetup,
)
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    VerdictClips,
    VerdictJudge,
)
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.lent.playback import ClipQueue
from omnia.plugins.reviewing.voice_answer.listening.spoken_typing import (
    TranscriptCleaner,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.grading import CoverageGrader
from omnia.plugins.reviewing.voice_answer.matching.judging import Judgement
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

logger = get_logger("voice_answer")

#: The recorder writes its file ~0.5 s after stop; past this a take that never came back fails.
STOP_WATCHDOG_MS = 10_000


class LentTurn:
    """One asked answer on one card: prompt, listen, hear, score, verdict, then ``done``.

    Args:
        card: The card on screen the answer is for.
        expected: What is asked.
        done: Gets the outcome, once (never after :meth:`cancel`).
        reader: Reads the settings and the hint ``card`` uses.
        bridge: The reviewer operations (timers, background work, the card on screen).
        recorder: Anki's recorder (Voice Answer's, on its chosen microphone).
        listener: Endpoints the take (Voice Answer's turn listener).
        transcriber: Builds the speech provider, pinned to the card's own speech model.
        checker: The answer check.
        clips: The verdict's clips (None: no verdict is said).
        queue: Says the prompt and the verdict.
    """

    def __init__(
        self,
        card: Any,
        expected: ExpectedAnswer,
        done: Callable[[SpokenOutcome], None],
        *,
        reader: CardReader,
        bridge: Any,
        recorder: Any,
        listener: Any,
        transcriber: Callable[..., Any],
        checker: AnswerChecker,
        clips: Optional[VerdictClips],
        queue: ClipQueue,
    ) -> None:
        self._card = card
        self._card_id = int(card.id)
        self._expected = expected
        self._done: Optional[Callable[[SpokenOutcome], None]] = done
        self._reader = reader
        self._settings = reader.settings(card)
        self._bridge = bridge
        self._recorder = recorder
        self._listener = listener
        self._transcriber = transcriber
        self._checker = checker.using(self._settings)
        self._clips = clips
        self._queue = queue
        self._turns = HandsFreePipeline(listener, bridge.single_shot)
        self._hooks = TurnHooks(
            on_speech=self._speech_started,
            on_end=self._stop,
            on_nothing=self._heard_nothing,
            on_lost=self._lost,
        )
        self._latency_s: Optional[float] = None
        self._listening = False
        self._stopped = False
        self._recorded = False
        # The answer was heard, or none came in time: only its outcome is left.
        self._over = False

    @property
    def live(self) -> bool:
        """Whether the turn still has an outcome to hand back."""
        return self._done is not None

    @property
    def waits(self) -> bool:
        """Whether it is still asking or listening: stopping it now loses no answer."""
        return self.live and not self._over

    def start(self) -> None:
        """Say the prompt, then listen."""
        self._queue.play(self._expected.prompt, self._listen)

    def cancel(self) -> None:
        """Drop the turn: nothing more is said, recorded or handed back."""
        self._done = None
        self._queue.cancel()
        self._close()

    # --- the listen ---------------------------------------------------------------------
    def _listen(self) -> None:
        if not self._on_screen():
            self.cancel()
            return
        try:
            self._recorder.start()
        # Boundary: whatever the platform's recorder raises is a message, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not record a lent answer: %s", exc)
            self._finish(SpokenOutcome.failed(message_of(exc)))
            return
        try:
            self._turns.listen(Endpointing.from_settings(self._settings), self._hooks)
        # Boundary: Qt's audio input failing to open is the learner's to know, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not listen for a lent answer: %s", exc)
            self._recorder.stop(lambda _data, _error: None)
            self._finish(SpokenOutcome.failed(message_of(exc)))
            return
        self._listening = True

    def _speech_started(self, event: TurnEvent) -> None:
        if self._latency_s is None:
            self._latency_s = event.at_ms / 1000

    def _heard_nothing(self) -> None:
        """Nothing was said in time: no answer, and its verdict."""
        if not self._listening:
            return
        self._over = True
        self._close()
        self._verdict(SpokenOutcome("", 0.0, NO_ANSWER))

    def _lost(self, reason: object) -> None:
        if not self._listening:
            return
        logger.warning("voice_answer: a lent listen was lost: %s", reason)
        self._close()
        self._finish(
            SpokenOutcome.failed(
                t(
                    "The microphone stopped: {error}",
                    "Micro đã dừng: {error}",
                    error=reason,
                )
            )
        )

    def _stop(self) -> None:
        """The take is over: hear what it said."""
        if not self._listening or self._stopped:
            return
        self._stopped = self._over = True
        self._listening = False
        self._turns.cancel()
        self._recorder.stop(self._on_recorded)
        self._bridge.single_shot(STOP_WATCHDOG_MS, self._watchdog)

    def _watchdog(self) -> None:
        if self.live and not self._recorded:
            self._finish(
                SpokenOutcome.failed(
                    t("The recording could not be saved.", "Không lưu được bản ghi âm.")
                )
            )

    def _close(self) -> None:
        """Close the listen and drop the recording, if one runs."""
        self._listening = False
        self._turns.cancel()
        if self._recorder.recording and not self._stopped:
            self._recorder.stop(lambda _data, _error: None)

    # --- the hearing --------------------------------------------------------------------
    def _on_recorded(self, data: bytes, error: str) -> None:
        self._recorded = True
        if not self.live:
            return
        if error or not data:
            self._finish(
                SpokenOutcome.failed(
                    error or t("Nothing was recorded.", "Không ghi âm được gì.")
                )
            )
            return
        hint = self._reader.hint(
            self._card, expected=self._expected.text, context=self._expected.context
        )
        language = self._reader.language(self._card)
        try:
            provider = self._transcriber(**self._reader.speech_pin(self._card))
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            self._finish(SpokenOutcome.failed(message_of(exc)))
            return
        self._bridge.run_in_background(
            lambda: hint.transcribe(provider, data, language=language).transcript,
            self._on_heard,
            lambda exc: self._finish(SpokenOutcome.failed(message_of(exc))),
        )

    def _on_heard(self, transcript: Any) -> None:
        if not self.live:
            return
        text = TranscriptCleaner().clean(str(getattr(transcript, "text", "") or ""))
        language = self._reader.language(self._card) or str(
            getattr(transcript, "language", "") or ""
        )
        self._verdict(self.outcome(text, language))

    def outcome(self, text: str, language: str) -> SpokenOutcome:
        """What ``text`` comes to as the expected answer, by the card's own check and score."""
        if not text:
            return SpokenOutcome("", 0.0, NO_ANSWER)
        answer = ModelAnswer(self._expected.text, stem=False)
        report = self._checker.first(text, answer, language)
        result = VoiceResult.taken(
            self._card_id,
            text,
            None,
            report=report,
            answer=answer,
            language=language,
            latency_s=self._latency_s,
        )
        verdict = VerdictJudge().judge(result)
        right = verdict == CORRECT
        if report is None or Judgement.of(report).correctness is None:
            score = 1.0 if right else 0.0
        else:
            spoken = CoverageGrader.from_settings(self._settings).model()
            score = spoken.score(report, result.spoken()).score
        return SpokenOutcome(text, score, CORRECT if right else INCORRECT)

    # --- the verdict --------------------------------------------------------------------
    def _verdict(self, outcome: SpokenOutcome) -> None:
        """Say the verdict when the card says verdicts aloud, then hand the outcome back."""
        setup = SpokenVerdictSetup.of(self._settings)
        says = setup.say and (outcome.verdict != CORRECT or setup.when_correct)
        if self._clips is None or not says or not self._on_screen():
            self._finish(outcome)
            return
        try:
            paths = [
                str(self._clips.pick(outcome.verdict)),
                str(self._clips.silence(setup.pause_s)),
            ]
        # Boundary: a clip that cannot be found or written is no reason to lose the answer.
        except (OSError, KeyError) as exc:
            logger.warning("voice_answer: could not say a lent verdict: %s", exc)
            self._finish(outcome)
            return
        self._queue.play(paths, lambda: self._finish(outcome))

    def _finish(self, outcome: SpokenOutcome) -> None:
        done = self._done
        self._done = None
        self._close()
        if done is None:
            return
        logger.info(
            "voice_answer: lent answer on card %s: %s (%.0f%%)",
            self._card_id,
            outcome.verdict,
            outcome.score * 100,
        )
        done(outcome)

    def _on_screen(self) -> bool:
        card = self._bridge.current_card()
        return card is not None and int(card.id) == self._card_id
